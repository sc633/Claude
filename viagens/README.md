# Viagens saindo de BH

Guia de viagens com três categorias, nesta ordem: avião, ônibus e trem. O destaque
é o trem Belo Horizonte–Vitória. Os destinos ficam em [`viagens.yaml`](viagens.yaml).

Opções com `leitor: buser` têm preço, saídas e duração lidos na página de rota da
Buser a cada execução; se a leitura falhar, vale o preço do arquivo. Voos usam a média dos
sites em `fontes_voo` e só atualizam se os três responderem. As demais
usam o preço digitado, marcado como "A confirmar". Use `--sem-rede` para gerar o
site só com o arquivo.

```bash
cd viagens
pip install -r requirements-dev.txt
python -m pytest -q
python -m buscador --config viagens.yaml --saida _site
python -m http.server -d _site 8000   # abra http://localhost:8000
```

O workflow `.github/workflows/carros.yml` publica a página em `/viagens/`.
