from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from core.models import BairroEntrega, Categoria, Horario, HorarioEspecial, Loja, Produto

PRODUTOS = [
    # (categoria, nome, descrição, preço, destaque)
    ("Gelo escamado", "Gelo P", "Saco com aproximadamente 10 kg", "10.00", False),
    ("Gelo escamado", "Gelo M", "Saco com aproximadamente 15 kg", "20.00", False),
    ("Gelo escamado", "Gelo G", "Saco com aproximadamente 20 kg", "30.00", False),
    ("Gelo escamado", "Gelo GG", "Saco com aproximadamente 25 kg", "40.00", False),
    ("Gelo filtrado", "Gelo Filtrado", "Saco de 5 kg", "20.00", False),
    ("Gelo saborizado", "Gelo Saborizado", "Pacote retangular de 185g para drink, ideal para copão de whisky e destilados. Sabores: maçã verde, maracujá, coco, melancia e morango (consultar disponibilidade)", "8.00", True),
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
                "whatsapp": "5521969809882",
                "cidade": "Saquarema",
                "chave_pix": "cd2f457d-5cc2-4708-959e-ef26b56bdbcf",
                "nome_recebedor_pix": "Erick Vignoli Maximo",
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

        # Bairros e taxas reais definidos por Erick em 17/12/2026.
        for ordem, (nome, taxa) in enumerate([
            ("Itaúna", "5.00"),
            ("Turfa", "5.00"),
            ("Leigos", "7.00"),
            ("Guarani", "8.00"),
            ("Porto da Roça", "8.00"),
        ]):
            BairroEntrega.objects.update_or_create(
                loja=loja, nome=nome,
                defaults={"taxa": Decimal(taxa), "ativo": True, "ordem": ordem},
            )

        self.stdout.write(self.style.SUCCESS("DOM GELADO populado: /dom-gelado/"))
