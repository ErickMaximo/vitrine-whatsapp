from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from core.models import Categoria, Horario, HorarioEspecial, Loja, Produto

PRODUTOS = [
    # (categoria, nome, descrição, preço, destaque)
    ("Gelo escamado", "Gelo P", "Saco com aproximadamente 10 kg", "10.00", False),
    ("Gelo escamado", "Gelo M", "Saco com aproximadamente 15 kg", "20.00", False),
    ("Gelo escamado", "Gelo G", "Saco com aproximadamente 20 kg", "30.00", False),
    ("Gelo escamado", "Gelo GG", "Saco com aproximadamente 25 kg", "40.00", False),
    ("Gelo filtrado", "Gelo Filtrado", "Saco de 5 kg", "20.00", False),
    ("Gelo saborizado", "Gelo Saborizado", "Consultar sabores disponíveis", "8.00", True),
]


class Command(BaseCommand):
    help = "Cria/atualiza a loja piloto DOM GELADO com catálogo e horários reais."

    def handle(self, *args, **options):
        loja, _ = Loja.objects.update_or_create(
            slug="dom-gelado",
            defaults={
                "nome": "DOM GELADO",
                "descricao": "Gelo escamado, filtrado e saborizado em Itaúna, Saquarema.",
                "endereco": "Rua das Garças, Itaúna, Saquarema-RJ (ao lado da Pousada das Garças)",
                "atendimento": "Delivery ou retirada",
                "formas_pagamento": "Pix, débito, crédito e dinheiro",
                "logo_static": "core/img/dom-gelado-logo.png",
                "cor_primaria": "#075985",
                "cor_secundaria": "#facc15",
                "ativa": True,
            },
        )

        categorias = {}
        for ordem, nome in enumerate(
            ["Gelo escamado", "Gelo filtrado", "Gelo saborizado"]
        ):
            categoria, _ = Categoria.objects.update_or_create(
                loja=loja, nome=nome, defaults={"ordem": ordem, "ativa": True}
            )
            categorias[nome] = categoria

        for ordem, (categoria, nome, descricao, preco, destaque) in enumerate(PRODUTOS):
            Produto.objects.update_or_create(
                loja=loja,
                nome=nome,
                defaults={
                    "categoria": categorias[categoria],
                    "descricao": descricao,
                    "preco": Decimal(preco),
                    "destaque": destaque,
                    "ativo": True,
                    "ordem": ordem,
                },
            )

        # Horário regular: sexta a domingo, 8h às 17h.
        for dia in (Horario.DiaSemana.SEXTA, Horario.DiaSemana.SABADO, Horario.DiaSemana.DOMINGO):
            Horario.objects.update_or_create(
                loja=loja,
                dia_semana=dia,
                defaults={"abre": time(8, 0), "fecha": time(17, 0)},
            )

        # Semana do Natal e virada: aberto todos os dias, 8h às 17h.
        dia = date(2026, 12, 21)
        while dia <= date(2027, 1, 1):
            HorarioEspecial.objects.update_or_create(
                loja=loja,
                data=dia,
                defaults={
                    "fechado": False,
                    "abre": time(8, 0),
                    "fecha": time(17, 0),
                    "motivo": "Natal e Ano Novo",
                },
            )
            dia += timedelta(days=1)

        self.stdout.write(self.style.SUCCESS("DOM GELADO populado: /dom-gelado/"))
