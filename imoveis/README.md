# Imóveis em Sete Lagoas

Robô que procura imóveis **à venda** em Sete Lagoas (MG) e cidades vizinhas e
publica um site com fotos, preço, preço por m², quartos, favoritos em destaque
e simulação de financiamento (SAC ou Price). Mesmo conceito do
[buscador de carros](../carros/README.md).

- **Site:** https://sc633.github.io/Claude/imoveis/ (link também no rodapé do site de carros)
- **Atualização:** junto com os carros, 2x por dia (perto da meia-noite e do meio-dia), no workflow
  `.github/workflows/carros.yml` (*Actions → Buscar carros e imóveis*).
  Se a busca de imóveis falhar, o site de carros sai normalmente e a página de
  imóveis anterior é mantida.

## Como mudar a busca

Tudo fica em [`config.yaml`](config.yaml):

- `busca`: preço máximo/mínimo, tipos (casa, apartamento, terreno, rural,
  comercial, outro), quartos mínimos, área mínima, cidades e palavras proibidas
  (leilão, aluguel…).
- `favoritos`: perfis que aparecem no topo, na ordem da lista. Cada um combina
  `tipos`, `quartos_min`, `area_min`, `preco_max` e `termos` (palavras do título
  ou do bairro, ex.: `termos: [canaa, "jardim cambui"]`).
- `financiamento`: entrada (%), juros ao ano, prazos e sistema padrão da
  simulação (dá para mudar no site também).
- `fontes`: URLs da OLX, cidades do ZAP/Viva Real e páginas de imobiliárias.

## Fontes

| Fonte | Como lê |
|---|---|
| OLX Imóveis | dados Next.js embutidos na página de busca (`__NEXT_DATA__` ou RSC) |
| ZAP Imóveis | API JSON `glue-api` usada pelo próprio site |
| Viva Real | mesma API do ZAP (grupo OLX), com o domínio do Viva Real |
| Sites de imobiliárias | dados estruturados JSON-LD (schema.org `RealEstateListing`, `House`, `Apartment`, `Offer`…) |

Se uma fonte falhar (bloqueio, mudança de layout), as outras continuam, o site
avisa e os anúncios vistos nos últimos 7 dias continuam aparecendo. As páginas
brutas de cada execução ficam no artefato `debug-imoveis` do Actions, para
ajustar o leitor quando um portal mudar.

## Rodar no computador

```bash
cd imoveis
pip install -r requirements-dev.txt
python -m pytest            # testes
python -m buscador --saida _site --debug _debug
python -m http.server -d _site 8000   # abra http://localhost:8000
```
