# Lista de desejos (memória do projeto)

Leia isto antes de mexer no projeto. Atualize ao final de cada sessão.

## Objetivo
Site https://sc633.github.io/Claude/desejos/ com os desejos de compra do dono: foto, menor
preço, ofertas de várias lojas e histórico. Pedido em 21/12/2026, depois que o dono achou
"péssimo" o primeiro site (artifact sem foto e sem preço automático).

## Estrutura
- Mesmo desenho de `../imoveis/`: `buscador/` (Python 3.12), `desejos.yaml`, `site/index.html`.
- `buscape.py` lê os cartões `data-testid="product-card"` do Buscapé e do Zoom (mesma empresa).
- `comparar.py` aceita só o MESMO produto: todos os números do `nome` (quantidades, modelo)
  têm que estar no nome da oferta, mais `precisa`, `sem`, semelhança mínima de 75% com `busca`,
  faixa de preço e piso de 35% da mediana (acessórios).
- O preço principal (`melhor`) é o menor entre `preco_link` (informado à mão) e as ofertas do
  mesmo produto. `regra: mesmo-produto` no JSON: histórico de antes dela é descartado.
- `historico.py` guarda o menor preço por dia (180 dias), lido do `desejos.json` publicado.
- `http.py` é cópia do de imóveis/carros: correção lá deve ser repetida aqui.
- Testes: `python -m pytest -q` em `desejos/` (42 passando em 23/12/2026).

## Regras e decisões
- Sempre responder em português (Brasil).
- Não contornar proteção anti-robô. O Mercado Livre redireciona para verificação de conta e a
  API dá 403: não ler direto. O servidor de fotos do Buscapé (image.zst.com.br) recusa
  navegador headless, mas abre normal no navegador do dono.
- Produto exclusivo de um vendedor (ex.: kit do Mercado Livre) não aparece nos comparadores.
  22/12/2026: o dono reclamou que o site mostrava como "menor preço" uma forma avulsa de
  R$ 17,99 no lugar do kit dele ("O link que te mandei era melhor"). Desde então esses itens
  levam `exclusivo: true` e o link do dono é o principal (preço em `preco_link`).
- 23/12/2026: o dono pediu "Quero o mesmo do link": nada de parecidos, só lojas que vendem o
  mesmo produto. E escolheu o visual "vitrine de loja", "escuro e moderno": grade contínua de
  cartões com foto em fundo branco, categorias nos botões do topo, ficha que sobe de baixo.
  Já rejeitou: artifact vermelho, etiquetas azuis e a versão lilás com destaque gigante.
- Falha nos desejos nunca pode impedir a publicação dos carros e imóveis.
- Novos desejos: o dono manda o link no chat e o Claude acrescenta no `desejos.yaml`.

## Pendências
- Deixar o dono adicionar desejos sozinho (ex.: por issue no GitHub) sem precisar do chat.
