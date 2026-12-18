import os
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
                "pedido_minimo": Decimal("30.00"),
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

        fotos_padrao = {
            "Gelo P": "core/img/dom-joinha.webp",
            "Gelo M": "core/img/dom-joinha.webp",
            "Gelo G": "core/img/dom-joinha.webp",
            "Gelo GG": "core/img/dom-joinha.webp",
            "Gelo Filtrado": "core/img/dom-praiano.webp",
            "Gelo Saborizado": "core/img/dom-saborizado.webp",
        }
        # Só semeia produtos se a loja ainda não tiver nenhum: depois que o
        # lojista edita/exclui no painel, o seed não pode recriar duplicados.
        produtos_seed = [] if Produto.objects.filter(loja=loja).exists() else PRODUTOS
        for ordem, (categoria, nome, descricao, preco, destaque) in enumerate(produtos_seed):
            produto, _ = Produto.objects.get_or_create(
                loja=loja,
                nome=nome,
                defaults={
                    "categoria": categorias[categoria],
                    "descricao": descricao,
                    "preco": Decimal(preco),
                    "destaque": destaque,
                    "ativo": True,
                    "ordem": ordem,
                    "foto_static": fotos_padrao.get(nome, ""),
                },
            )
            if not produto.foto_static and not produto.foto_dados:
                produto.foto_static = fotos_padrao.get(nome, "")
                produto.save(update_fields=["foto_static"])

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
        bairros_seed = [] if BairroEntrega.objects.filter(loja=loja).exists() else [
            ("Itaúna", "5.00"),
            ("Turfa", "5.00"),
            ("Leigos", "7.00"),
            ("Guarani", "8.00"),
            ("Porto da Roça", "8.00"),
        ]
        for ordem, (nome, taxa) in enumerate(bairros_seed):
            BairroEntrega.objects.get_or_create(
                loja=loja, nome=nome,
                defaults={"taxa": Decimal(taxa), "ativo": True, "ordem": ordem},
            )

        # Admin do painel via variáveis de ambiente (Render > Environment):
        # ADMIN_USERNAME e ADMIN_PASSWORD criam/atualizam o superusuário e
        # vinculam como dono da loja. Sem as variáveis, nada é criado.
        usuario = os.environ.get("ADMIN_USERNAME", "").strip()
        senha = os.environ.get("ADMIN_PASSWORD", "")
        if usuario and senha:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            admin, _ = User.objects.get_or_create(username=usuario)
            admin.is_staff = admin.is_superuser = True
            admin.set_password(senha)
            admin.save()
            if loja.dono_id != admin.id:
                loja.dono = admin
                loja.save(update_fields=["dono"])
            self.stdout.write(f"Admin do painel pronto: {usuario}")

        self.stdout.write(self.style.SUCCESS("DOM GELADO populado: /dom-gelado/"))
