import json
import secrets
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Prefetch
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .models import BairroEntrega, Categoria, ItemPedido, Loja, Pedido, Produto
from .pix import payload_pix


def home(request):
    return render(request, "core/home.html")


def loja_detail(request, slug):
    loja = get_object_or_404(Loja, slug=slug, ativa=True)
    categorias = (
        Categoria.objects.filter(loja=loja, ativa=True)
        .prefetch_related(
            Prefetch(
                "produtos",
                queryset=Produto.objects.filter(loja=loja).order_by("ordem", "nome"),
            )
        )
        .order_by("ordem", "nome")
    )
    bairros = loja.bairros.filter(ativo=True)
    return render(
        request,
        "core/loja.html",
        {
            "loja": loja,
            "categorias": categorias,
            "bairros": bairros,
            "status": loja.status(),
        },
    )


def _erro(mensagem, status=400):
    return JsonResponse({"erro": mensagem}, status=status)


@require_POST
def criar_pedido(request, slug):
    """Salva o pedido e devolve o link do WhatsApp já formatado.

    Preços e taxa vêm sempre do banco — o navegador só manda ids e
    quantidades, então ninguém adultera valor pelo cliente.
    """
    loja = get_object_or_404(Loja, slug=slug, ativa=True)
    try:
        dados = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _erro("Dados inválidos.")

    nome = str(dados.get("nome", "")).strip()
    telefone = str(dados.get("telefone", "")).strip()
    tipo = dados.get("tipo")
    pagamento = dados.get("pagamento")
    if not nome or not telefone:
        return _erro("Informe nome e telefone.")
    if tipo not in Pedido.Tipo.values:
        return _erro("Escolha entrega ou retirada.")
    if pagamento not in Pedido.Pagamento.values:
        return _erro("Escolha a forma de pagamento.")

    itens_pedidos = dados.get("itens") or []
    if not itens_pedidos:
        return _erro("O carrinho está vazio.")

    quantidades = {}
    for item in itens_pedidos:
        try:
            produto_id = int(item["id"])
            quantidade = int(item["quantidade"])
        except (KeyError, TypeError, ValueError):
            return _erro("Item inválido no carrinho.")
        if quantidade < 1 or quantidade > 999:
            return _erro("Quantidade inválida.")
        quantidades[produto_id] = quantidades.get(produto_id, 0) + quantidade

    produtos = {
        p.id: p
        for p in Produto.objects.filter(loja=loja, id__in=quantidades, ativo=True)
    }
    if len(produtos) != len(quantidades):
        return _erro("Algum produto do carrinho não está mais disponível.")

    bairro = None
    endereco = str(dados.get("endereco", "")).strip()
    taxa = None
    if tipo == Pedido.Tipo.ENTREGA:
        if not endereco:
            return _erro("Informe o endereço de entrega.")
        bairro = BairroEntrega.objects.filter(
            loja=loja, id=dados.get("bairro_id"), ativo=True
        ).first()
        if not bairro:
            return _erro("Escolha um bairro atendido.")
        taxa = bairro.taxa
    else:
        taxa = Decimal("0")

    troco_para = None
    if pagamento == Pedido.Pagamento.DINHEIRO and dados.get("troco_para"):
        try:
            troco_para = Decimal(str(dados["troco_para"]).replace(",", "."))
        except InvalidOperation:
            return _erro("Valor de troco inválido.")

    subtotal = sum(
        (produtos[pid].preco * qtd for pid, qtd in quantidades.items()),
        Decimal("0"),
    )
    if loja.pedido_minimo and subtotal < loja.pedido_minimo:
        return _erro(f"Pedido mínimo de R$ {loja.pedido_minimo:.2f}.")
    total = subtotal + (taxa or Decimal("0"))

    with transaction.atomic():
        pedido = Pedido.objects.create(
            loja=loja,
            codigo=secrets.token_hex(3).upper(),
            cliente_nome=nome,
            cliente_telefone=telefone,
            tipo=tipo,
            bairro=bairro,
            endereco=endereco if tipo == Pedido.Tipo.ENTREGA else "",
            pagamento=pagamento,
            troco_para=troco_para,
            observacao=str(dados.get("observacao", "")).strip(),
            subtotal=subtotal,
            taxa_entrega=taxa,
            total=total,
        )
        ItemPedido.objects.bulk_create(
            ItemPedido(
                pedido=pedido,
                produto=produtos[pid],
                nome=produtos[pid].nome,
                preco_unitario=produtos[pid].preco,
                quantidade=qtd,
            )
            for pid, qtd in quantidades.items()
        )

    return JsonResponse(
        {
            "codigo": pedido.codigo,
            "total": str(pedido.total),
            "whatsapp_url": pedido.whatsapp_url(),
            "pix_qr_url": (
                f"/{loja.slug}/pedido/{pedido.codigo}/pix-qr.svg"
                if pedido.pagamento == Pedido.Pagamento.PIX and loja.chave_pix
                else None
            ),
            "mensagem": pedido.mensagem_whatsapp(),
        },
        status=201,
    )


def pix_qr(request, slug, codigo):
    """SVG do QR Code Pix do pedido, com valor total e código como txid."""
    import io

    import segno

    pedido = get_object_or_404(
        Pedido, loja__slug=slug, codigo=codigo, pagamento=Pedido.Pagamento.PIX
    )
    if not pedido.loja.chave_pix:
        return HttpResponse(status=404)
    payload = payload_pix(
        pedido.loja.chave_pix,
        pedido.loja.nome_recebedor_pix or pedido.loja.nome,
        pedido.loja.cidade or "Brasil",
        valor=pedido.total,
        txid=pedido.codigo,
    )
    buffer = io.BytesIO()
    segno.make(payload, error="m").save(buffer, kind="svg", scale=6, border=2)
    return HttpResponse(buffer.getvalue(), content_type="image/svg+xml")


# ---------------------------------------------------------------- painel
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.utils import timezone as dj_timezone


def _lojas_do_usuario(user):
    if user.is_superuser:
        return Loja.objects.all()
    return Loja.objects.filter(dono=user)


def _loja_do_painel(request):
    lojas = _lojas_do_usuario(request.user)
    slug = request.GET.get("loja") or request.POST.get("loja")
    loja = lojas.filter(slug=slug).first() if slug else lojas.first()
    return lojas, loja


def _dias_semana(loja):
    from .models import Horario
    existentes = {h.dia_semana: h for h in loja.horarios.all()}
    return [
        {"numero": numero, "nome": nome, "horario": existentes.get(numero)}
        for numero, nome in Horario.DiaSemana.choices
    ]


@login_required
def painel(request):
    lojas, loja = _loja_do_painel(request)
    pedidos = []
    resumo = {"hoje": 0, "novos": 0, "total_hoje": Decimal("0")}
    if loja:
        pedidos = (
            loja.pedidos.select_related("bairro")
            .prefetch_related("itens")
            .order_by("-criado_em")[:50]
        )
        hoje = dj_timezone.localdate()
        do_dia = loja.pedidos.filter(criado_em__date=hoje).exclude(
            status=Pedido.Status.CANCELADO
        )
        resumo = {
            "hoje": do_dia.count(),
            "novos": loja.pedidos.filter(status=Pedido.Status.NOVO).count(),
            "total_hoje": sum((p.total for p in do_dia), Decimal("0")),
        }
    return render(request, "core/painel.html", {
        "lojas": lojas, "loja": loja, "pedidos": pedidos,
        "resumo": resumo, "status_choices": Pedido.Status.choices,
        "produtos": loja.produtos.select_related("categoria") if loja else [],
        "categorias": loja.categorias.all() if loja else [],
        "bairros": loja.bairros.all() if loja else [],
        "mascotes": MASCOTES,
        "dias_semana": _dias_semana(loja) if loja else [],
        "horarios_especiais": (
            loja.horarios_especiais.filter(data__gte=dj_timezone.localdate())
            if loja else []),
    })


@login_required
@require_POST
def painel_pedido_status(request, pedido_id):
    pedido = get_object_or_404(
        Pedido, id=pedido_id, loja__in=_lojas_do_usuario(request.user)
    )
    novo = request.POST.get("status")
    if novo in Pedido.Status.values:
        pedido.status = novo
        pedido.save(update_fields=["status"])
        messages.success(request, f"Pedido {pedido.codigo}: {pedido.get_status_display()}.")
    return redirect(f"/painel/?loja={pedido.loja.slug}")


def _decimal_form(valor):
    try:
        return Decimal(str(valor).strip().replace(".", "").replace(",", ".")
                       if "," in str(valor) else str(valor).strip())
    except (InvalidOperation, AttributeError):
        return None


@login_required
@require_POST
def painel_produto(request):
    """Cria ou edita produto (preço, ativo/esgotado) da loja do usuário."""
    _, loja = _loja_do_painel(request)
    if not loja:
        return redirect("/painel/")
    produto_id = request.POST.get("produto_id")
    if produto_id:
        produto = get_object_or_404(Produto, id=produto_id, loja=loja)
    else:
        categoria = loja.categorias.filter(id=request.POST.get("categoria_id")).first()
        if not categoria:
            categoria = loja.categorias.first()
        produto = Produto(loja=loja, categoria=categoria)
    nome = request.POST.get("nome", "").strip()
    preco = _decimal_form(request.POST.get("preco", ""))
    if nome:
        produto.nome = nome
    produto.descricao = request.POST.get("descricao", produto.descricao).strip()
    if preco is not None and preco >= 0:
        produto.preco = preco
    produto.ativo = request.POST.get("ativo") == "on"
    foto = request.FILES.get("foto")
    mascote = request.POST.get("mascote", "")
    if foto:
        if foto.size > 2 * 1024 * 1024:
            messages.error(request, "Foto muito grande (máximo 2 MB).")
            return redirect(f"/painel/?loja={loja.slug}#produtos")
        import base64
        tipo = foto.content_type or "image/png"
        produto.foto_dados = (
            f"data:{tipo};base64," + base64.b64encode(foto.read()).decode())
        produto.foto_static = ""
    elif mascote:
        if mascote in dict(MASCOTES):
            produto.foto_static = mascote
            produto.foto_dados = ""
    produto.save()
    messages.success(request, f"Produto “{produto.nome}” salvo.")
    return redirect(f"/painel/?loja={loja.slug}#produtos")


@login_required
@require_POST
def painel_bairro(request):
    """Cria ou edita bairro e taxa de entrega."""
    _, loja = _loja_do_painel(request)
    if not loja:
        return redirect("/painel/")
    bairro_id = request.POST.get("bairro_id")
    bairro = (get_object_or_404(BairroEntrega, id=bairro_id, loja=loja)
              if bairro_id else BairroEntrega(loja=loja))
    nome = request.POST.get("nome", "").strip()
    if nome:
        bairro.nome = nome
    taxa_raw = request.POST.get("taxa", "").strip()
    bairro.taxa = _decimal_form(taxa_raw) if taxa_raw else None
    bairro.ativo = request.POST.get("ativo") == "on"
    bairro.save()
    messages.success(request, f"Bairro “{bairro.nome}” salvo.")
    return redirect(f"/painel/?loja={loja.slug}#bairros")


MASCOTES = [
    ("core/img/dom-praiano.webp", "Dom praiano"),
    ("core/img/dom-apontando.webp", "Dom apontando"),
    ("core/img/dom-joinha.webp", "Dom joinha com saco de gelo"),
    ("core/img/dom-saborizado.webp", "Dom com pacotes saborizados"),
    ("core/img/dom-comemorando.webp", "Dom comemorando"),
    ("core/img/dom-oculos.webp", "Dom de óculos"),
]


@login_required
@require_POST
def painel_pedido_excluir(request, pedido_id):
    pedido = get_object_or_404(
        Pedido, id=pedido_id, loja__in=_lojas_do_usuario(request.user)
    )
    slug, codigo = pedido.loja.slug, pedido.codigo
    pedido.delete()
    messages.success(request, f"Pedido {codigo} excluído.")
    return redirect(f"/painel/?loja={slug}")


@login_required
@require_POST
def painel_horarios(request):
    """Edita horários regulares e especiais da loja."""
    from datetime import date as _date
    from .models import Horario, HorarioEspecial
    _, loja = _loja_do_painel(request)
    if not loja:
        return redirect("/painel/")
    acao = request.POST.get("acao")
    if acao == "regular":
        for dia in range(7):
            abre = request.POST.get(f"abre_{dia}")
            fecha = request.POST.get(f"fecha_{dia}")
            aberto = request.POST.get(f"aberto_{dia}") == "on"
            if aberto and abre and fecha:
                Horario.objects.update_or_create(
                    loja=loja, dia_semana=dia,
                    defaults={"abre": abre, "fecha": fecha})
            else:
                Horario.objects.filter(loja=loja, dia_semana=dia).delete()
        messages.success(request, "Horários da semana salvos.")
    elif acao == "especial":
        try:
            data = _date.fromisoformat(request.POST.get("data", ""))
        except ValueError:
            messages.error(request, "Data inválida.")
            return redirect(f"/painel/?loja={loja.slug}#horarios")
        fechado = request.POST.get("fechado") == "on"
        HorarioEspecial.objects.update_or_create(
            loja=loja, data=data,
            defaults={
                "fechado": fechado,
                "abre": None if fechado else (request.POST.get("abre") or None),
                "fecha": None if fechado else (request.POST.get("fecha") or None),
                "motivo": request.POST.get("motivo", "").strip(),
            })
        messages.success(request, f"Horário especial de {data:%d/%m/%Y} salvo.")
    elif acao == "excluir_especial":
        HorarioEspecial.objects.filter(
            loja=loja, id=request.POST.get("especial_id")).delete()
        messages.success(request, "Horário especial excluído.")
    return redirect(f"/painel/?loja={loja.slug}#horarios")


@login_required
@require_POST
def painel_produto_excluir(request, produto_id):
    produto = get_object_or_404(
        Produto, id=produto_id, loja__in=_lojas_do_usuario(request.user)
    )
    slug, nome = produto.loja.slug, produto.nome
    produto.delete()
    messages.success(request, f"Produto “{nome}” excluído.")
    return redirect(f"/painel/?loja={slug}#produtos")
