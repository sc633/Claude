# Viagens saindo de BH

Guia de viagens com três categorias, nesta ordem: avião, ônibus e trem. O destaque
é o trem Belo Horizonte–Vitória. Os destinos ficam em [`viagens.yaml`](viagens.yaml).

Por enquanto os preços são digitados no arquivo e marcados como "A confirmar":
vieram de pesquisa em sites de comparação, não da página de venda. Ainda não há
leitura automática de preços.

```bash
cd viagens
pip install -r requirements-dev.txt
python -m pytest -q
python -m buscador --config viagens.yaml --saida _site
python -m http.server -d _site 8000   # abra http://localhost:8000
```

O workflow `.github/workflows/carros.yml` publica a página em `/viagens/`.
