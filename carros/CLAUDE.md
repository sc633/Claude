# Busca de carros — Sete Lagoas (memória do projeto)

Leia isto antes de mexer no projeto. Atualize ao final de cada sessão.

## Objetivo
Site público (https://sc633.github.io/Claude/) com carros usados em Sete Lagoas e
região até R$ 60 mil (entrada + financiamento), atualizado 3x/dia por GitHub Actions.

Favoritos (ordem de prioridade):
1. Fusion, Civic, Bravo ("The Champions")
2. Fiorino (prioridade)
3. Sandero, Logan, Onix, HB20, Gol, Punto, Tracker, Vectra; Renault em geral

## Estrutura
- `buscador/` — pacote Python 3.12 (curl_cffi, PyYAML, pytest). Rodar: `python -m buscador`.
- `buscador/fontes/` — webmotors (API JSON), olx (payload Next.js), mobiauto (`__NEXT_DATA__`,
  pula `type=="ads"`, paginação `/pagina-N`), lojas (JSON-LD, AutoCerto, Mobiauto), instagram
  (Meta Graph API `business_discovery`, lê bio e site da bio).
- `config.yaml` — fontes, cidades, filtros. `lojas.yaml` — catálogo de lojas (aba "Lojas").
- `site/index.html` — página estática; filtro de cidade em chips (multi-seleção).
- `.github/workflows/carros.yml` (na raiz do repo) — cron `41 10,15,21 * * *`.
- Testes: `python -m pytest -q` em `carros/` (116 passando em 16/12/2026).

## Regras e decisões
- Sempre responder em português (Brasil).
- Sempre olhar a bio do Instagram das lojas (o site costuma estar lá).
- Lojas fora do ramo (ex.: roupa) saem da lista; filtro de conta detecta isso.
- Não contornar proteção anti-robô (AWS WAF da RevendaMais: sites da Porto e Centro).
- Plataforma AutoCerto (LM, HS, M7, Tales, Bona, Carmo): lida em `/Veiculos`; motos descartadas.
- Repetidos entre fontes viram um só (vendedor + ano + preço); preferência: lojas, mobiauto,
  webmotors, olx, instagram.
- Sem recurso de "ocultar" anúncio (usuário não quer).
- Segredos só em GitHub Secrets (`IG_TOKENS`/`IG_TOKEN`, `IG_USER_ID`); nunca no chat nem no código.
- Branch padrão: `claude/github-mobile-setup-9owc69` (push nela publica o site).

## Missão permanente (pedido do usuário)
"Voce deve buscar sempre aperfeiçoar esse site. Buscar novos pots, novos anuncios. Prucurar lojas de sete lagoas!"
A cada sessão: comparar vendedores de `anuncios.json` publicado com `lojas.yaml` e cadastrar as lojas novas;
procurar Instagram/site das lojas sem link (sempre olhar a bio); testar se cada fonte ainda traz carros;
procurar novas fontes de anúncios; registrar aqui o que foi feito.

## Pendências
- Instagram: erro "(#10) Application does not have permission". Usuário precisa gerar token
  novo com `instagram_manage_insights`, estender e atualizar o secret `IG_TOKENS`.
- Nota (0–10) e opinião por carro: comparação com FIPE, km/ano, problemas crônicos,
  descrição do anúncio. Pedido e ainda não iniciado.
- Confirmar Instagram de Conquist, Ela, 424, VT e Seven Car.
