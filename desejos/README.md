# Lista de desejos

Robô que procura o menor preço de cada item da lista de desejos de compra e
publica um site com fotos, ofertas de várias lojas e histórico de preço.

- **Site:** https://sc633.github.io/Claude/desejos/
- **Atualização:** junto com carros e imóveis, 2x por dia (meia-noite e meio-dia de Brasília),
  pelo workflow `.github/workflows/carros.yml`.

## Como adicionar um desejo

Edite [`desejos.yaml`](desejos.yaml) e faça push na branch publicada. Cada item tem:

| Campo | Para que serve |
|---|---|
| `nome` | como aparece no site |
| `categoria` | agrupa no site |
| `link` | o link original do produto (botão "Meu link") |
| `busca` | palavras procuradas no comparador |
| `precisa` / `sem` | palavras obrigatórias / proibidas no nome da oferta |
| `preco_alvo` | o site avisa quando o menor preço chega nele |
| `preco_min` / `preco_max` | descartam ofertas fora da faixa |
| `quantidade`, `prioridade`, `nota`, `comprado` | o resto da ficha |

## Fontes

| Fonte | Como lê |
|---|---|
| Buscapé | cartões `product-card` da página de busca (compara Magalu, Amazon, Americanas, KaBuM…) |
| Zoom | mesmo layout do Buscapé; só é usado se o Buscapé falhar |

O Mercado Livre pede verificação de conta para robôs e a API dele exige login,
então ele não é lido direto. O link original fica no site.

## Rodar no computador

```bash
cd desejos
pip install -r requirements-dev.txt
python -m pytest
python -m buscador --config desejos.yaml --saida _site --debug _debug
python -m http.server -d _site 8000   # abra http://localhost:8000
```
