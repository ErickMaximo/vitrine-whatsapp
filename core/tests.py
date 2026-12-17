from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Horario, HorarioEspecial, Loja, Produto

TZ = ZoneInfo("America/Sao_Paulo")


class LojaStatusTests(TestCase):
    def setUp(self):
        self.loja = Loja.objects.create(nome="Loja Teste", slug="loja-teste")
        Horario.objects.create(
            loja=self.loja, dia_semana=4, abre=time(8, 0), fecha=time(17, 0)
        )

    def test_aberto_dentro_do_horario(self):
        sexta_10h = datetime(2026, 12, 18, 10, 0, tzinfo=TZ)
        self.assertTrue(self.loja.status(sexta_10h)["aberto"])

    def test_fechado_fora_do_horario(self):
        sexta_18h = datetime(2026, 12, 18, 18, 0, tzinfo=TZ)
        self.assertFalse(self.loja.status(sexta_18h)["aberto"])

    def test_horario_especial_vence_o_regular(self):
        # 25/12/2026 é sexta; especial fecha a loja mesmo no horário regular.
        HorarioEspecial.objects.create(
            loja=self.loja, data=date(2026, 12, 25), fechado=True, motivo="Natal"
        )
        natal_10h = datetime(2026, 12, 25, 10, 0, tzinfo=TZ)
        self.assertFalse(self.loja.status(natal_10h)["aberto"])


class LojaPageTests(TestCase):
    def test_catalogo_lista_produtos_e_precos(self):
        loja = Loja.objects.create(nome="DOM GELADO", slug="dom-gelado")
        categoria = Categoria.objects.create(loja=loja, nome="Gelo escamado")
        Produto.objects.create(
            loja=loja,
            categoria=categoria,
            nome="Gelo P",
            descricao="Saco com aproximadamente 10 kg",
            preco=Decimal("10.00"),
        )
        resposta = self.client.get(reverse("loja_detail", args=["dom-gelado"]))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Gelo P")
        self.assertContains(resposta, "10,00")

    def test_loja_inexistente_retorna_404(self):
        resposta = self.client.get("/nao-existe/")
        self.assertEqual(resposta.status_code, 404)
