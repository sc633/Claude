# Busca de imóveis — Sete Lagoas (memória do projeto)

Leia isto antes de mexer no projeto. Atualize ao final de cada sessão.

## Objetivo
Site público (https://sc633.github.io/Claude/imoveis/) com imóveis à venda em Sete Lagoas
e região, atualizado 3x/dia junto com o site de carros (mesmo workflow).

## Estrutura
- Mesmo desenho de `../carros/`: `buscador/` (Python 3.12), `config.yaml`, `site/index.html`.
- `buscador/fontes/` — olx (payload Next.js), grupozap (ZAP e Viva Real, API glue-api),
  imobiliarias (JSON-LD schema.org). Registro em `fontes/__init__.py`.
- `http.py` e `historico.py` são cópias dos de carros: correção lá deve ser repetida aqui.
- `.github/workflows/carros.yml` (raiz) roda os imóveis depois dos carros, com
  `continue-on-error`; se falhar, republica a página anterior. Artefato `debug-imoveis`
  guarda as páginas brutas para ajustar os leitores.
- Testes: `python -m pytest -q` em `imoveis/` (86 passando em 16/12/2026).

## Regras e decisões
- Sempre responder em português (Brasil).
- Não contornar proteção anti-robô: se um portal bloquear, desligar a fonte no config.
- Falha nos imóveis nunca pode impedir a publicação dos carros.
- Preferências do site ficam no localStorage com prefixo `imoveis:` (mesmo domínio dos carros).
- Repetidos entre portais viram um só (tipo + preço + área + quartos + bairro, só com área e
  bairro preenchidos); preferência: imobiliarias, zap, vivareal, olx. ZAP e Viva Real repetem
  quase tudo entre si.
- ZAP/Viva Real vêm sem título: o título é montado dos dados (`texto.titulo_montado`).
- Referência de preço (`referencia.py`): preço/m² contra a mediana do mesmo tipo no bairro
  (≥4 amostras) ou na cidade (≥5). Selo a partir de 20% abaixo; acima de 60% abaixo o site
  pede para conferir a área (quase sempre erro no anúncio). Áreas impossíveis para o tipo
  (`filtros.AREA_MAX`) são descartadas antes.
- Branch padrão: `claude/github-mobile-setup-9owc69` (push nela publica o site).

## Situação (teste real no Actions em 16/12/2026)
- OLX 663 coletados / 184 no filtro; ZAP 512 / 472; Viva Real 512 / 4 (resto repetido).
- 660 imóveis no site: casa 343, lote 159, apartamento 158. Todas as fontes funcionaram.

## Pendências
- Usuário ainda não definiu faixa de preço, tipos e bairros preferidos: valores atuais são
  padrão (R$ 50–500 mil; casa, apartamento, terreno; 2+ quartos).
- Avaliação por imóvel além do preço/m² (estado, documentação) não iniciada.
- Cadastrar sites de imobiliárias de Sete Lagoas em `fontes.imobiliarias.urls`.
