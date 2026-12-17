# Case Vitrine WhatsApp — rascunho para LinkedIn

> Rascunho para revisão do Erick. Não publicar sem o ok dele.
> Antes de postar: anexar o GIF de demonstração (roteiro no fim) e,
> se quiser, um print do catálogo e um do painel.

## Post sugerido

Eu tenho um comércio de gelo em Saquarema. E eu sou desenvolvedor.
Então resolvi juntar as duas coisas. 🧊

O problema é simples e todo comércio local conhece: o cliente chama no
WhatsApp, pergunta o preço, pergunta se entrega no bairro dele, monta o
pedido na conversa — e o lojista perde tempo respondendo o que um
catálogo responderia sozinho.

Criei a **Vitrine WhatsApp**: um catálogo digital onde o cliente vê os
produtos e preços, monta o carrinho, escolhe o bairro (com a taxa de
entrega já calculada), paga no Pix pelo QR Code gerado na hora e envia
o pedido formatado direto pro WhatsApp da loja. Sem baixar aplicativo,
sem criar conta.

Do outro lado, o lojista tem um painel pra editar produtos, preços e
taxas e acompanhar os pedidos — que ficam salvos no banco antes mesmo
de a conversa abrir.

O piloto é real: é o meu próprio comércio, o DOM GELADO, já no ar e
recebendo pedido pelo link. Nada de projeto fictício pra portfólio.

Algumas decisões que tomei no caminho:
• Multi-loja desde o banco — um novo cliente é cadastro + tema, não reescrita
• WhatsApp por link, sem API oficial: zero custo por mensagem
• Preço e taxa calculados no servidor, nunca vindos do navegador
• Django + HTML/CSS/JS puros, deploy contínuo a cada push

Stack: Python, Django, Postgres, Render.

Se você tem um comércio local e vende pelo WhatsApp, me chama — a
vitrine foi feita pra replicar. E se você é dev, o código tá no GitHub:
github.com/ErickMaximo/vitrine-whatsapp

Demo ao vivo: bit.ly/dom-gelado

#desenvolvimentoweb #django #python #comerciolocal #saquarema #fullstack

## Roteiro do GIF de demonstração (30–45s, tela do celular)

1. Abrir o link curto e mostrar o catálogo carregando (2s)
2. Rolar pelos produtos e tocar "+" em dois itens (8s)
3. Abrir o carrinho, escolher entrega e o bairro — taxa aparece (8s)
4. Escolher Pix e mostrar o QR Code com o valor (6s)
5. Tocar em enviar e mostrar a mensagem formatada no WhatsApp (6s)
6. Cortar para o painel do lojista com o pedido listado (5s)

Gravar em vertical, sem mostrar número de telefone pessoal nem a
chave Pix de perto. Ferramentas gratuitas: gravação de tela do próprio
celular + conversão para GIF, ou ScreenToGif no PC.
