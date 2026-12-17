# Vitrine WhatsApp

Catálogo digital para comércio local: o cliente vê os produtos, monta o
carrinho e envia o pedido formatado pelo WhatsApp da loja — sem baixar
aplicativo e sem criar conta. O lojista edita produtos, preços, horários
e taxas de entrega num painel próprio e acompanha os pedidos recebidos.

**Loja piloto no ar:** [DOM GELADO](https://vitrine-whatsapp.onrender.com/dom-gelado/)
(comércio de gelo em Itaúna, Saquarema-RJ) · link curto de divulgação:
https://bit.ly/dom-gelado

> Demo em plano gratuito: a primeira visita após um período sem acesso
> pode demorar cerca de um minuto para "acordar" o servidor.

## O problema

Comércio local vende pelo WhatsApp, mas o pedido chega bagunçado:
"quanto tá o gelo?", "entrega aqui?", "manda dois grandes e um pequeno".
A Vitrine organiza isso sem tirar o cliente do WhatsApp: o catálogo
mostra produto, preço, taxa por bairro e se a loja está aberta; o
carrinho monta a mensagem pronta; e o pedido fica salvo no banco antes
de abrir a conversa.

## Funcionalidades

**Para o cliente**
- Catálogo por categoria, com busca, selo de novidade e produto esgotado
- Status aberto/fechado automático, incluindo horários especiais
  (feriado, Natal, Ano Novo)
- Carrinho com quantidades e subtotal em tempo real
- Checkout com entrega ou retirada, taxa por bairro, forma de pagamento
  (Pix, débito, crédito ou dinheiro, com campo de troco) e observação
- QR Code Pix estático gerado por pedido, já com o valor total e o
  código do pedido
- Pedido enviado formatado para o WhatsApp da loja via link `wa.me`

**Para o lojista**
- Painel próprio em `/painel/`, com login
- Pedidos recebidos com status e resumo do dia
- Edição de produtos, preços, bairros e taxas de entrega
- Django Admin disponível para a configuração completa da loja

**Por baixo**
- Multi-loja desde o banco: cada loja tem seu endereço (`/dom-gelado/`),
  então um novo cliente é cadastro + tema, não reescrita
- Preços e taxa sempre calculados no servidor a partir do banco —
  o navegador envia só IDs e quantidades
- Pedido e itens salvos em transação antes de gerar o link do WhatsApp
- Seed idempotente (`popular_dom_gelado`) que cria a loja piloto sem
  sobrescrever edições feitas no painel
- Testes automatizados cobrindo catálogo, status, checkout, Pix e painel

## Stack

- Python + Django, templates HTML/CSS/JS puros (mobile-first, sem build)
- SQLite no desenvolvimento; Postgres em produção via `DATABASE_URL`
  (Neon) — no Render Free o disco é efêmero, então sem banco externo os
  pedidos e edições do painel somem a cada spin-down/redeploy
- Gunicorn + WhiteNoise em produção
- Deploy no Render (plano gratuito), com deploy automático a cada push
  na branch `main`

## Decisões técnicas

- **WhatsApp por link (`wa.me`), sem API oficial:** zero custo por
  mensagem e zero risco de banimento do número da loja.
- **Pagamento fora do sistema no MVP:** Pix, débito, crédito e dinheiro
  na entrega/retirada, do jeito que o comércio já opera. O QR Pix é
  estático, então a conferência do recebimento é manual no app do
  banco; confirmação automática exigiria API de PSP com webhook (v2).
- **Django + templates puros:** login, painel, ORM e migrations prontos,
  sem framework de front para manter — o foco é o lojista usar, não a
  stack aparecer.
- **Multi-loja desde o início:** o piloto é uma loja, mas o modelo já
  separa lojas, categorias, produtos, horários, bairros e pedidos.

## Rodando localmente (Windows)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py popular_dom_gelado
python manage.py runserver
```

Abra http://127.0.0.1:8000/ — o catálogo piloto fica em `/dom-gelado/`
e o painel em `/painel/`.

Para rodar os testes:

```powershell
python manage.py test
```

## Configurando uma loja

No Django Admin (`/admin/`): cadastre a loja, categorias, produtos,
horários (regulares e especiais), bairros e taxas de entrega, o
WhatsApp de pedidos (só números, com DDI e DDD) e a chave Pix.
Taxa de bairro vazia aparece como "a combinar" no checkout.

Em produção, as variáveis de ambiente são `SECRET_KEY`, `DEBUG=False`,
`PYTHON_VERSION`, `DATABASE_URL` e as credenciais do admin inicial
(`ADMIN_USERNAME` / `ADMIN_PASSWORD`) — nenhuma delas vai para o código.

## Roadmap

- [x] Semana 0: repositório, projeto Django e primeiro deploy
- [x] Semana 1: catálogo multi-loja, status aberto/fechado
- [x] Semana 2: carrinho, checkout com taxa por bairro, Pix e WhatsApp
- [x] Semana 3: painel do lojista (pedidos, produtos e taxas)
- [x] Banco persistente em produção (Postgres via `DATABASE_URL`)
- [ ] GIF de demonstração e case publicado
- [ ] v2: confirmação automática de Pix via API de PSP com webhook
