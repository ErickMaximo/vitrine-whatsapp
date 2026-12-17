# Vitrine WhatsApp

Catálogo digital para comércio local: o cliente vê os produtos, monta o
carrinho e envia o pedido formatado pelo WhatsApp da loja — sem baixar
aplicativo. O lojista edita produtos, preços e horários num painel e
acompanha os pedidos recebidos.

> **Status:** Semana 3 — painel do lojista em `/painel/` (pedidos, produtos e taxas), catálogo com pedido pelo WhatsApp em `/dom-gelado/`.
> Loja piloto: DOM GELADO (Saquarema-RJ).

## Stack

- Python + Django (templates HTML/CSS/JS puros)
- SQLite no desenvolvimento; Postgres em produção via `DATABASE_URL`
  (no Render Free o disco é efêmero: sem banco externo, pedidos e edições
  do painel somem a cada spin-down/redeploy)
- Gunicorn + WhiteNoise em produção
- Deploy demo no Render (plano gratuito)

## Rodando localmente (Windows)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py popular_dom_gelado
python manage.py runserver
```

Abra http://127.0.0.1:8000/

## Roadmap

- [x] Semana 0: repositório, projeto Django e primeiro deploy
- [x] Semana 1: catálogo da loja (multi-loja desde o banco), status aberto/fechado
- [x] Semana 2: carrinho, checkout com taxa por bairro, pedido salvo + WhatsApp
- [x] Semana 3: painel do lojista (login, pedidos com status, produtos e taxas)
- [ ] Semana 4: README completo, GIF de demonstração e case no LinkedIn

## Decisões técnicas

- **Multi-loja desde o banco:** cada loja tem seu endereço (`/dom-gelado`),
  replicar para um novo cliente é cadastro + tema, não reescrita.
- **WhatsApp por link (`wa.me`):** sem API oficial, sem custo por mensagem.
  O pedido é salvo no banco antes de abrir o WhatsApp.
- **Pagamento fora do sistema no MVP:** Pix, débito, crédito e dinheiro
  na entrega/retirada, como o comércio já opera.

## Configurando a loja

No Django Admin (`/admin/`): cadastre bairros e taxas de entrega, o
WhatsApp de pedidos (só números, com DDI e DDD) e a chave Pix da loja.
Taxa de bairro vazia aparece como "a combinar" no checkout.
