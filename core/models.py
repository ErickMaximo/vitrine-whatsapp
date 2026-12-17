from django.conf import settings
from django.db import models
from django.utils import timezone


class Loja(models.Model):
    dono = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="lojas",
        help_text="Usuário que gerencia a loja no painel",
    )
    nome = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, help_text="Endereço da loja, ex.: dom-gelado")
    descricao = models.TextField(blank=True)
    endereco = models.CharField(max_length=255, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True, help_text="Só números, com DDI e DDD")
    instagram = models.CharField(max_length=80, blank=True)
    chave_pix = models.CharField(max_length=140, blank=True)
    cidade = models.CharField(max_length=60, blank=True, help_text="Cidade da loja (usada no QR Code Pix)")
    nome_recebedor_pix = models.CharField(max_length=120, blank=True, help_text="Nome do recebedor no QR Code Pix")
    formas_pagamento = models.CharField(max_length=160, blank=True)
    atendimento = models.CharField(
        max_length=160, blank=True, help_text="Ex.: Delivery ou retirada"
    )
    logo_static = models.CharField(
        max_length=255, blank=True, help_text="Caminho da logo dentro de static/"
    )
    cor_primaria = models.CharField(max_length=7, default="#075985")
    cor_secundaria = models.CharField(max_length=7, default="#facc15")
    pedido_minimo = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    ativa = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def horario_do_dia(self, data):
        """Horário especial da data vence o horário regular da semana."""
        especial = self.horarios_especiais.filter(data=data).first()
        if especial:
            if especial.fechado:
                return None
            return especial.abre, especial.fecha
        regular = self.horarios.filter(dia_semana=data.weekday()).first()
        if not regular:
            return None
        return regular.abre, regular.fecha

    def _formatar_espera(self, delta):
        minutos = int(delta.total_seconds() // 60)
        if minutos < 60:
            return f"{max(minutos, 1)} min"
        horas, resto = divmod(minutos, 60)
        if horas < 24:
            return f"{horas}h{resto:02d}" if resto else f"{horas}h"
        dias, horas = divmod(horas, 24)
        return f"{dias}d {horas}h" if horas else f"{dias}d"

    def status(self, agora=None):
        from datetime import datetime, timedelta
        agora = timezone.localtime(agora or timezone.now())
        horario = self.horario_do_dia(agora.date())
        if horario:
            abre, fecha = horario
            if abre <= agora.time() < fecha:
                fecha_dt = timezone.make_aware(
                    datetime.combine(agora.date(), fecha), agora.tzinfo)
                return {
                    "aberto": True,
                    "texto": f"Aberto agora · fecha às {fecha:%H:%M}",
                    "referencia": f"Fecha em {self._formatar_espera(fecha_dt - agora)}",
                }
        # Fechado: procura a próxima abertura nos próximos 14 dias.
        for dias in range(0, 15):
            data = agora.date() + timedelta(days=dias)
            horario = self.horario_do_dia(data)
            if not horario:
                continue
            abre_dt = timezone.make_aware(
                datetime.combine(data, horario[0]), agora.tzinfo)
            if abre_dt > agora:
                quando = "hoje" if dias == 0 else (
                    "amanhã" if dias == 1 else data.strftime("%d/%m"))
                return {
                    "aberto": False,
                    "texto": f"Fechado · abre {quando} às {horario[0]:%H:%M}",
                    "referencia": f"Abre daqui a {self._formatar_espera(abre_dt - agora)}",
                }
        return {"aberto": False, "texto": "Fechado", "referencia": ""}


class Categoria(models.Model):
    loja = models.ForeignKey(Loja, on_delete=models.CASCADE, related_name="categorias")
    nome = models.CharField(max_length=100)
    ordem = models.PositiveIntegerField(default=0)
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ["ordem", "nome"]
        constraints = [
            models.UniqueConstraint(fields=["loja", "nome"], name="categoria_unica_por_loja")
        ]

    def __str__(self):
        return f"{self.loja} · {self.nome}"


class Produto(models.Model):
    loja = models.ForeignKey(Loja, on_delete=models.CASCADE, related_name="produtos")
    categoria = models.ForeignKey(
        Categoria, on_delete=models.CASCADE, related_name="produtos"
    )
    nome = models.CharField(max_length=120)
    descricao = models.CharField(max_length=255, blank=True)
    preco = models.DecimalField(max_digits=8, decimal_places=2)
    foto_static = models.CharField(max_length=255, blank=True)
    # Foto enviada pelo painel, guardada como data URI no banco (persistente
    # no Neon; disco da hospedagem gratuita é efêmero).
    foto_dados = models.TextField(blank=True)
    destaque = models.BooleanField(default=False)
    ativo = models.BooleanField(default=True, help_text="Desmarque quando esgotar")
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "nome"]

    def __str__(self):
        return f"{self.nome} ({self.loja})"

    @property
    def foto_url(self):
        if self.foto_dados:
            return self.foto_dados
        if self.foto_static:
            from django.templatetags.static import static
            return static(self.foto_static)
        return ""


class Horario(models.Model):
    class DiaSemana(models.IntegerChoices):
        SEGUNDA = 0, "Segunda-feira"
        TERCA = 1, "Terça-feira"
        QUARTA = 2, "Quarta-feira"
        QUINTA = 3, "Quinta-feira"
        SEXTA = 4, "Sexta-feira"
        SABADO = 5, "Sábado"
        DOMINGO = 6, "Domingo"

    loja = models.ForeignKey(Loja, on_delete=models.CASCADE, related_name="horarios")
    dia_semana = models.IntegerField(choices=DiaSemana.choices)
    abre = models.TimeField()
    fecha = models.TimeField()

    class Meta:
        ordering = ["dia_semana"]
        constraints = [
            models.UniqueConstraint(fields=["loja", "dia_semana"], name="horario_unico_por_dia")
        ]

    def __str__(self):
        return f"{self.loja} · {self.get_dia_semana_display()} {self.abre:%H:%M}-{self.fecha:%H:%M}"


class HorarioEspecial(models.Model):
    loja = models.ForeignKey(
        Loja, on_delete=models.CASCADE, related_name="horarios_especiais"
    )
    data = models.DateField()
    fechado = models.BooleanField(default=False)
    abre = models.TimeField(null=True, blank=True)
    fecha = models.TimeField(null=True, blank=True)
    motivo = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["data"]
        constraints = [
            models.UniqueConstraint(fields=["loja", "data"], name="horario_especial_unico_por_data")
        ]

    def __str__(self):
        return f"{self.loja} · {self.data:%d/%m/%Y} {self.motivo}".strip()


def formatar_brl(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class BairroEntrega(models.Model):
    loja = models.ForeignKey(Loja, on_delete=models.CASCADE, related_name="bairros")
    nome = models.CharField(max_length=100)
    # Taxa vazia = "a combinar" (confirmada com o cliente no WhatsApp).
    taxa = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    ativo = models.BooleanField(default=True)
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "nome"]
        constraints = [
            models.UniqueConstraint(fields=["loja", "nome"], name="bairro_unico_por_loja")
        ]

    def __str__(self):
        taxa = formatar_brl(self.taxa) if self.taxa is not None else "a combinar"
        return f"{self.nome} ({taxa})"


class Pedido(models.Model):
    class Tipo(models.TextChoices):
        ENTREGA = "entrega", "Entrega"
        RETIRADA = "retirada", "Retirada na loja"

    class Pagamento(models.TextChoices):
        PIX = "pix", "Pix"
        DEBITO = "debito", "Débito"
        CREDITO = "credito", "Crédito"
        DINHEIRO = "dinheiro", "Dinheiro"

    class Status(models.TextChoices):
        NOVO = "novo", "Novo"
        CONFIRMADO = "confirmado", "Confirmado"
        PREPARANDO = "preparando", "Preparando"
        SAIU = "saiu", "Saiu para entrega"
        ENTREGUE = "entregue", "Entregue"
        CANCELADO = "cancelado", "Cancelado"

    loja = models.ForeignKey(Loja, on_delete=models.CASCADE, related_name="pedidos")
    codigo = models.CharField(max_length=12, unique=True, editable=False)
    cliente_nome = models.CharField(max_length=120)
    cliente_telefone = models.CharField(max_length=30)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.ENTREGA)
    bairro = models.ForeignKey(
        BairroEntrega, on_delete=models.SET_NULL, null=True, blank=True
    )
    endereco = models.CharField(max_length=255, blank=True)
    pagamento = models.CharField(max_length=10, choices=Pagamento.choices)
    troco_para = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    observacao = models.TextField(blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    taxa_entrega = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    total = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NOVO)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"Pedido {self.codigo} · {self.cliente_nome} · {formatar_brl(self.total)}"

    def mensagem_whatsapp(self):
        linhas = [f"*Pedido {self.codigo} — {self.loja.nome}*", ""]
        for item in self.itens.all():
            linhas.append(
                f"{item.quantidade}x {item.nome} — {formatar_brl(item.subtotal)}"
            )
        linhas.append("")
        linhas.append(f"Subtotal: {formatar_brl(self.subtotal)}")
        if self.tipo == self.Tipo.ENTREGA:
            if self.taxa_entrega is None:
                linhas.append("Taxa de entrega: a combinar")
            else:
                linhas.append(f"Taxa de entrega: {formatar_brl(self.taxa_entrega)}")
        linhas.append(f"*Total: {formatar_brl(self.total)}*")
        linhas.append("")
        linhas.append(f"Nome: {self.cliente_nome}")
        linhas.append(f"Telefone: {self.cliente_telefone}")
        if self.tipo == self.Tipo.ENTREGA:
            linhas.append(f"Entrega: {self.endereco}")
            if self.bairro:
                linhas.append(f"Bairro: {self.bairro.nome}")
        else:
            linhas.append("Retirada na loja")
        pagamento = self.get_pagamento_display()
        if self.pagamento == self.Pagamento.DINHEIRO and self.troco_para:
            pagamento += f" (troco para {formatar_brl(self.troco_para)})"
        if self.pagamento == self.Pagamento.PIX:
            pagamento += " (aguardando conferência do recebimento)"
        linhas.append(f"Pagamento: {pagamento}")
        if self.observacao:
            linhas.append(f"Obs.: {self.observacao}")
        return "\n".join(linhas)

    def whatsapp_url(self):
        from urllib.parse import quote

        numero = "".join(c for c in self.loja.whatsapp if c.isdigit())
        if not numero:
            return None
        return f"https://wa.me/{numero}?text={quote(self.mensagem_whatsapp())}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(
        Produto, on_delete=models.SET_NULL, null=True, blank=True
    )
    nome = models.CharField(max_length=120)
    preco_unitario = models.DecimalField(max_digits=8, decimal_places=2)
    quantidade = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.preco_unitario * self.quantidade

    def __str__(self):
        return f"{self.quantidade}x {self.nome}"
