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
