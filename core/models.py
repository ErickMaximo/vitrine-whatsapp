from django.db import models
from django.utils import timezone


class Loja(models.Model):
    nome = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, help_text="Endereço da loja, ex.: dom-gelado")
    descricao = models.TextField(blank=True)
    endereco = models.CharField(max_length=255, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True, help_text="Só números, com DDI e DDD")
    instagram = models.CharField(max_length=80, blank=True)
    chave_pix = models.CharField(max_length=140, blank=True)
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

    def status(self, agora=None):
        agora = timezone.localtime(agora or timezone.now())
        horario = self.horario_do_dia(agora.date())
        if not horario:
            return {"aberto": False, "texto": "Fechado hoje"}
        abre, fecha = horario
        if abre <= agora.time() < fecha:
            return {
                "aberto": True,
                "texto": f"Aberto agora · fecha às {fecha:%H:%M}",
            }
        if agora.time() < abre:
            return {"aberto": False, "texto": f"Fechado · abre hoje às {abre:%H:%M}"}
        return {"aberto": False, "texto": "Fechado por hoje"}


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
    destaque = models.BooleanField(default=False)
    ativo = models.BooleanField(default=True, help_text="Desmarque quando esgotar")
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "nome"]

    def __str__(self):
        return f"{self.nome} ({self.loja})"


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
