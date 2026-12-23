# Carros em Sete Lagoas

Robô que procura carros usados à venda em Sete Lagoas (MG), até R$ 60 mil, e
publica um site com fotos, preços, favoritos em destaque e simulação de
financiamento.

- **Site:** https://sc633.github.io/Claude/ (depois de ativado, veja abaixo)
- **Atualização:** automática, 2x por dia (perto da meia-noite e do meio-dia), pelo GitHub Actions
  (`.github/workflows/carros.yml`). Também dá para rodar na mão em *Actions → Buscar carros → Run workflow*.

## Como mudar a busca

Tudo fica em [`config.yaml`](config.yaml):

- `busca`: preço máximo/mínimo, ano mínimo, km máximo, cidades e palavras proibidas
  (leilão, sinistro…).
- `favoritos`: modelos que aparecem no topo, na ordem da lista.
- `financiamento`: entrada, juros e prazos padrão da simulação (dá para mudar no site também).
- `fontes`: URLs de busca do Webmotors e da OLX, e páginas de estoque de lojas
  (sites que publicam dados schema.org/JSON-LD).

## Fontes

| Fonte | Como lê |
|---|---|
| Webmotors | API JSON usada pelo próprio site |
| OLX | JSON `__NEXT_DATA__` da página de busca |
| Sites de lojas | dados estruturados JSON-LD (schema.org `Car`/`Product`) |

Se uma fonte falhar (bloqueio, mudança de layout), as outras continuam e o
rodapé do site mostra o erro. As páginas brutas da última execução ficam no
artefato `debug-paginas` da execução do Actions, para ajustar o leitor.

## Rodar no computador

```bash
cd carros
pip install -r requirements-dev.txt
python -m pytest            # testes
python -m buscador --saida _site --debug _debug
python -m http.server -d _site 8000   # abra http://localhost:8000
```
