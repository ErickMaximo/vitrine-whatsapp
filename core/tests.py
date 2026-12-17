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


import json

from .models import BairroEntrega, Pedido


class PedidoTests(TestCase):
    def setUp(self):
        self.loja = Loja.objects.create(
            nome="DOM GELADO", slug="dom-gelado", whatsapp="5522999999999"
        )
        categoria = Categoria.objects.create(loja=self.loja, nome="Gelo escamado")
        self.gelo_p = Produto.objects.create(
            loja=self.loja, categoria=categoria, nome="Gelo P", preco=Decimal("10.00")
        )
        self.esgotado = Produto.objects.create(
            loja=self.loja, categoria=categoria, nome="Gelo X",
            preco=Decimal("5.00"), ativo=False,
        )
        self.bairro = BairroEntrega.objects.create(
            loja=self.loja, nome="Itaúna", taxa=Decimal("7.00")
        )

    def _post(self, dados):
        return self.client.post(
            "/dom-gelado/pedido/", data=json.dumps(dados),
            content_type="application/json",
        )

    def _dados(self, **extra):
        dados = {
            "nome": "Maria", "telefone": "22999999999", "tipo": "entrega",
            "bairro_id": self.bairro.id, "endereco": "Rua A, 123",
            "pagamento": "pix",
            "itens": [{"id": self.gelo_p.id, "quantidade": 2}],
        }
        dados.update(extra)
        return dados

    def test_pedido_salvo_com_taxa_e_link_whatsapp(self):
        resposta = self._post(self._dados())
        self.assertEqual(resposta.status_code, 201)
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.subtotal, Decimal("20.00"))
        self.assertEqual(pedido.total, Decimal("27.00"))
        self.assertIn("wa.me/5522999999999", resposta.json()["whatsapp_url"])
        self.assertIn(pedido.codigo, resposta.json()["mensagem"])

    def test_retirada_sem_taxa(self):
        resposta = self._post(self._dados(tipo="retirada", bairro_id=None, endereco=""))
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(Pedido.objects.get().total, Decimal("20.00"))

    def test_produto_esgotado_rejeitado(self):
        resposta = self._post(
            self._dados(itens=[{"id": self.esgotado.id, "quantidade": 1}])
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(Pedido.objects.count(), 0)

    def test_carrinho_vazio_rejeitado(self):
        resposta = self._post(self._dados(itens=[]))
        self.assertEqual(resposta.status_code, 400)


from .pix import payload_pix


class PixTests(TestCase):
    def test_payload_contem_chave_valor_e_txid(self):
        payload = payload_pix(
            "loja@exemplo.com", "DOM GELADO", "Saquarema",
            valor=Decimal("27.00"), txid="ABC123",
        )
        self.assertIn("br.gov.bcb.pix", payload)
        self.assertIn("loja@exemplo.com", payload)
        self.assertIn("540527.00", payload)
        self.assertIn("ABC123", payload)
        self.assertTrue(payload.startswith("000201"))

    def test_qr_svg_do_pedido_pix(self):
        loja = Loja.objects.create(
            nome="DOM GELADO", slug="dom-gelado",
            chave_pix="loja@exemplo.com", cidade="Saquarema",
        )
        pedido = Pedido.objects.create(
            loja=loja, codigo="ABC123", cliente_nome="Maria",
            cliente_telefone="22999999999", pagamento="pix",
            subtotal=Decimal("20.00"), taxa_entrega=Decimal("7.00"),
            total=Decimal("27.00"),
        )
        resposta = self.client.get(f"/dom-gelado/pedido/{pedido.codigo}/pix-qr.svg")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "image/svg+xml")


class PainelTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        self.dono = User.objects.create_user("erick", password="senha-teste-123")
        self.outro = User.objects.create_user("outro", password="senha-teste-123")
        self.loja = Loja.objects.create(nome="DOM GELADO", slug="dom-gelado", dono=self.dono)
        categoria = Categoria.objects.create(loja=self.loja, nome="Gelo")
        self.produto = Produto.objects.create(
            loja=self.loja, categoria=categoria, nome="Gelo P", preco=Decimal("10.00"))
        self.pedido = Pedido.objects.create(
            loja=self.loja, codigo="XYZ789", cliente_nome="Maria",
            cliente_telefone="22999999999", pagamento="pix",
            subtotal=Decimal("10.00"), taxa_entrega=Decimal("5.00"),
            total=Decimal("15.00"))

    def test_painel_exige_login(self):
        resposta = self.client.get("/painel/")
        self.assertEqual(resposta.status_code, 302)
        self.assertIn("/painel/login/", resposta.url)

    def test_dono_ve_pedidos_e_muda_status(self):
        self.client.force_login(self.dono)
        resposta = self.client.get("/painel/")
        self.assertContains(resposta, "XYZ789")
        self.client.post(f"/painel/pedido/{self.pedido.id}/status/",
                         {"status": "confirmado"})
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, "confirmado")

    def test_outro_usuario_nao_ve_nem_altera(self):
        self.client.force_login(self.outro)
        resposta = self.client.get("/painel/")
        self.assertNotContains(resposta, "XYZ789")
        resposta = self.client.post(
            f"/painel/pedido/{self.pedido.id}/status/", {"status": "cancelado"})
        self.assertEqual(resposta.status_code, 404)

    def test_dono_edita_preco_e_disponibilidade(self):
        self.client.force_login(self.dono)
        self.client.post("/painel/produto/", {
            "loja": "dom-gelado", "produto_id": self.produto.id,
            "nome": "Gelo P", "descricao": "", "preco": "12,50"})
        self.produto.refresh_from_db()
        self.assertEqual(self.produto.preco, Decimal("12.50"))
        self.assertFalse(self.produto.ativo)

    def test_preco_no_html_sem_virgula_para_o_js(self):
        # Regressão do R$NaN: data-preco precisa ir com ponto decimal.
        resposta = self.client.get("/dom-gelado/")
        self.assertContains(resposta, 'data-preco="10.00"')
        self.assertNotContains(resposta, 'data-preco="10,00"')


class AtualizacaoTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.dono = get_user_model().objects.create_user("dono2", password="senha-teste-123")
        self.loja = Loja.objects.create(
            nome="DOM GELADO", slug="dom-gelado", dono=self.dono,
            pedido_minimo=Decimal("30.00"))
        categoria = Categoria.objects.create(loja=self.loja, nome="Gelo")
        self.produto = Produto.objects.create(
            loja=self.loja, categoria=categoria, nome="Gelo P",
            preco=Decimal("10.00"), foto_static="core/img/dom-joinha.webp")

    def test_status_com_referencia(self):
        from datetime import time as _time
        from .models import Horario
        Horario.objects.create(loja=self.loja, dia_semana=4,
                               abre=_time(8, 0), fecha=_time(17, 0))
        from django.utils import timezone as tz
        from datetime import datetime
        sexta_10h = tz.make_aware(datetime(2026, 12, 18, 10, 0))
        status = self.loja.status(agora=sexta_10h)
        self.assertTrue(status["aberto"])
        self.assertEqual(status["referencia"], "Fecha em 7h")
        quinta_10h = tz.make_aware(datetime(2026, 12, 17, 10, 0))
        status = self.loja.status(agora=quinta_10h)
        self.assertFalse(status["aberto"])
        self.assertEqual(status["referencia"], "Abre daqui a 22h")

    def test_pedido_abaixo_do_minimo_recusado(self):
        import json as _json
        resposta = self.client.post(
            "/dom-gelado/pedido/",
            data=_json.dumps({
                "nome": "Maria", "telefone": "22999999999", "tipo": "retirada",
                "pagamento": "pix",
                "itens": [{"id": self.produto.id, "quantidade": 1}],
            }), content_type="application/json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("mínimo", resposta.json()["erro"])

    def test_excluir_pedido_no_painel(self):
        pedido = Pedido.objects.create(
            loja=self.loja, codigo="DEL123", cliente_nome="Maria",
            cliente_telefone="22999999999", pagamento="pix",
            subtotal=Decimal("30.00"), total=Decimal("30.00"))
        self.client.force_login(self.dono)
        self.client.post(f"/painel/pedido/{pedido.id}/excluir/")
        self.assertFalse(Pedido.objects.filter(id=pedido.id).exists())

    def test_horarios_e_foto_mascote_no_painel(self):
        self.client.force_login(self.dono)
        dados = {"loja": "dom-gelado", "acao": "regular"}
        for dia in range(7):
            dados[f"abre_{dia}"] = "08:00"
            dados[f"fecha_{dia}"] = "17:00"
        dados["aberto_4"] = "on"
        self.client.post("/painel/horarios/", dados)
        self.assertEqual(self.loja.horarios.count(), 1)
        self.client.post("/painel/produto/", {
            "loja": "dom-gelado", "produto_id": self.produto.id,
            "nome": "Gelo P", "descricao": "", "preco": "10,00", "ativo": "on",
            "mascote": "core/img/dom-oculos.webp"})
        self.produto.refresh_from_db()
        self.assertEqual(self.produto.foto_static, "core/img/dom-oculos.webp")
