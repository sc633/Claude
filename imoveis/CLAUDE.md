# Busca de imóveis — Sete Lagoas (memória do projeto)

Leia isto antes de mexer no projeto. Atualize ao final de cada sessão.

## Objetivo
Site público (https://sc633.github.io/Claude/imoveis/) com imóveis à venda em Sete Lagoas
e região, atualizado 2x/dia, meia-noite e meio-dia, junto com o site de carros (mesmo workflow).

## Estrutura
- Mesmo desenho de `../carros/`: `buscador/` (Python 3.12), `config.yaml`, `site/index.html`.
- `buscador/fontes/` — olx (payload Next.js), grupozap (ZAP e Viva Real, API glue-api),
  imobiliarias (JSON-LD schema.org). Registro em `fontes/__init__.py`.
- `http.py` e `historico.py` são cópias dos de carros: correção lá deve ser repetida aqui.
- `.github/workflows/carros.yml` (raiz) roda os imóveis depois dos carros, com
  `continue-on-error`; se falhar, republica a página anterior. Artefato `debug-imoveis`
  guarda as páginas brutas para ajustar os leitores.
- Testes: `python -m pytest -q` em `imoveis/` (277 passando em 27/12/2026; os de financiamento usam o Node).

## Regras e decisões
- Preferências do usuário: aba Imóveis só com casa e apartamento (19/12/2026), terrenos em aba própria
  (23/12/2026); até R$ 600 mil e sem mínimo de
  quartos (21/12/2026);
  só Sete Lagoas e prioridade para bairros perto do centro (21/12/2026); Olinto Alvim acima de
  todos, nas duas grafias (os portais escrevem "Olinto Alvin"). Lista de bairros em
  `config.yaml` (escolhida por conhecimento geral, sem mapa: o usuário pode corrigir). Ele
  quer mais anúncios e variedade, mas sem mudar cidade, preço ou quartos.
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
- Avisos (`avisos.py`): ágio/repasse de financiamento e documentação irregular viram aviso no
  cartão (nada é escondido) e ficam fora da média do bairro. "Pode ser financiada" NÃO é repasse.
- Dados impossíveis são descartados em `filtros.com_dados_plausiveis`: área acima do limite do
  tipo, condomínio/IPTU acima de R$ 10 mil ou de 2% do preço.
- Repetidos: mesmo imóvel entre portais, mesmo anúncio republicado na mesma fonte (título +
  preço + área) e cópia antiga guardada do histórico quando o anúncio volta com outro código.
- OLX recebe a faixa de preço da busca na URL (`ps`/`pe`), para gastar menos páginas.
- Branch padrão: `claude/github-mobile-setup-9owc69` (push nela publica o site).

## Lições aprendidas
- Fotos do ZAP/Viva Real vêm com marcadores (`{description}`, `{action}`, `{width}x{height}`);
  marcador que sobra na URL quebra a imagem. Em 21/12/2026 o formato mudou e 61% dos cards
  ficaram "Sem foto". O diagnóstico do Actions agora abre 3 fotos por fonte (`== foto`).
- Antes de publicar, seguir a regra do site: backup `claude/backup-site-AAAA-MM-DD[letra]`
  registrado em `carros/memoria/oficina.md`.

- Imobiliárias (21/12/2026): ImobiBrasil (Lago, Inovae, Recanto) lê a listagem
  `?pag=N` (BuyAction em JSON-LD); Imobzi (Maria José) lê o bloco `ng-state`; Bemquerer abre cada
  imóvel (modo `detalhes`, até 30 por listagem). No 1º teste: 366 lidos, 210 no filtro.
  Exclusiva (timeout) e Portal 7 (401) bloqueiam robôs: fora. Wanderlei Mendes (ImobiBrasil)
  não publica preço nem na página do imóvel: fora.
- Alterosa (26/12/2026, pedida pelo usuário): plataforma `imoview` (Universal Software), lista em JSON por POST em
  `/imoveis/ajax/`, 20 por página; serve para outras imobiliárias com o mesmo sistema (fotos em cdn.imoview.com.br).
  "Residencial" lá é casa. Teste real: 220 lidos, 126 no filtro, só 4 já estavam no site. `http.py` ganhou `post`
  (só nos imóveis; os carros não usam).
- Mais imobiliárias (26/12/2026), teste real (no filtro / já no site): Carlos 137/3, Aloysio 311/23, Breno Campolina
  190/92 (as três `imoview`), Imperial 22/1, Casa Sete 9/0 (`imobibrasil`). Sites diferentes são lidos ao mesmo tempo
  (`SITES_AO_MESMO_TEMPO`); páginas do mesmo site vão em fila, com pausa.
- Sem leitor ainda: Del Rey (delreyimoveis.imb.br, lista por `retornar-imoveis-disponiveis`), Sonhare
  (sonhareimoveis.com.br, passou a dar timeout no teste: ir com calma), Cláudia (WordPress, com preços digitados
  errado), Immobile (Imoview antigo: `imoveis/ajax/` respondeu vazio), VS (imobiliariavs.com.br, robots permite),
  Marcão e Maciel.
- Contas de Instagram pedidas pelo usuário (22): `contas-instagram.yaml`, para quando houver token.
- Ramon Garcias (27/12/2026, pedida pelo usuário): `plataformas/loft.py`, plataforma Loft/Vista. O robots.txt pede para
  não usar a busca: a lista vem do mapa do site e abre uma página por imóvel (347 em Sete Lagoas, ~1,8 s cada, uns
  10 min, em paralelo com as outras). O site está liberado na rede do ambiente.
- Aba Leilão (27/12/2026, pedido do usuário): `buscador/leiloes.py` lê o PNCP (API aberta, município 3167202,
  leilão eletrônico e presencial) em toda rodada e guarda só terreno/imóvel. Se o portal falhar, ficam os anteriores
  e a tela diz quando foi a última conferência. "Marcado" é calculado na tela, pela hora da sessão em Brasília; com
  leilão marcado aparece um ponto na aba e uma faixa no topo. Em 2026 houve dois: 23/04 e 24/06.
- Abas Loteamentos e Na planta (27/12/2026, pedido do usuário): `empreendimentos.yaml`, mantido à mão com fonte em
  cada item; o preço de hoje vem dos anúncios do site que citam o nome (`termos`). Os dados vieram de resumos de
  busca: os sites das empresas não abrem daqui. Ao revisar, mudar `conferidos_em`. Não são lançamento: Mercês
  Ferrari, Porto Seguro, GranCittà Zurique e Villa Bella Milão (prontos ou revenda).
- Teto do Minha Casa Minha Vida Faixas 1/2 em Sete Lagoas: R$ 235 mil (não os R$ 275 mil que os sites citam).
- Amortização (27/12/2026, pedido do usuário): seção da aba Financiamento (`#amortizacao`), contas em
  `site/amortizacao-regras.js` e tela em `site/amortizacao.js`. Taxa nominal ÷ 12; a efetiva do SBPE é convertida
  ao passar do simulador. A calculadora que ele mandou de exemplo (Investidor Sardinha) não abre daqui.
- Favorito "Perto do Olinto Alvim" (27/12/2026, pedido do usuário): bairros até ~1,2 km da Rua Adolar, mais Boa Vista.
  Medição: ruas do OpenStreetMap + bairro oficial de cada uma pelo ViaCEP. NÃO usar as coordenadas do Chaves na
  Mão: ele localiza o Olinto Alvim na RUA Olinto Alvim (Boa Vista), a ~2 km do bairro. As distâncias de Canaã e
  Jardim Cambuí abaixo vieram de lá e também são duvidosas.
- Chaves na Mão (22/12/2026): `fontes/chavesnamao.py`. O robots.txt proíbe "?" (paginação): o leitor
  segue só páginas por quartos/bairro e para no 1º 403/429. Área e vagas vêm do bloco do mapa
  (`listingPreview`). 1º teste: 234 lidos, 129 no filtro, 78 claramente novos e 38 talvez repetidos
  (mesmo tipo, preço, quartos e bairro, mas sem área para confirmar: não juntar às cegas).
- Casa Mineira (22/12/2026): 403 nas duas primeiras tentativas, só abriu insistindo; mesmo grupo do
  Imovelweb. Tratada como bloqueio: fora.
- Aba Financiamento (22/12/2026, pedido do usuário): `site/financiamento-regras.js` (números e contas,
  testados no Node) e `site/financiamento.js` (tela). Tudo para imóvel USADO no Sudeste: MCMV Faixas 1 a 3
  financia 80%, Classe Média 60% (IN MCID 45, art. 6º), Pró-Cotista 50% e renda até R$ 12 mil, SBPE 80% no
  SAC e 70% na Price. A trava de 65% da Faixa 3 (IN 30) foi revogada pela IN 45. Sete Lagoas é Capital
  Regional: teto R$ 235 mil nas Faixas 1/2. Os 80% das Faixas 1 a 3 são o teto usual do banco.
  Cada faixa é uma linha própria (faixa-1, faixa-2, faixa-3), a pedido do usuário; o simulador mostra só a
  da renda informada. Subsídio estimado pela fórmula dos arts. 53/54 da IN 48/2022 (MG, Capital Regional;
  usado recebe metade; pessoa sozinha, 30% disso), sem o fator de área para não prometer a mais.
- PENDENTE: em 23/12/2026 as taxas e tetos de 17/12 ainda não valiam (dependem de regulamentação, esperados
  para 2027). Confirmar o início (hoje são uma opção no
  simulador, desligada). Quando valerem, passar NOVAS para as tabelas e atualizar CONFERIDO_EM.
- Taxa do SBPE (11,49%) vem de notícias: o site da Caixa recusou o acesso. gov.br e Agência Brasil abrem.
- Aba Terrenos (23/12/2026): mesma lista da tela, filtrada por `daAba()`. Card mostra preço por m² em vez
  de parcela (as linhas da aba Financiamento são para imóvel pronto). Terreno abaixo de 40% do preço/m² da
  cidade perde o destaque e pede para conferir a localização (`referencia.TERRENO_FORA_DO_PADRAO`): o ZAP
  põe no "Centro" lotes do Vale do Sol. Medição sem a OLX: 255 terrenos.
- Aba Sítios (23/12/2026, tipo `rural`): fora da média de preço por m² (tamanhos incomparáveis). Medição sem a
  OLX: 16, porque o teto de R$ 600 mil corta a maioria (no Chaves na Mão passaram 8 de 41).
- Limites por tipo (`busca.por_tipo`, 23/12/2026): só `rural` vai a R$ 1 milhão e inclui 11 cidades vizinhas.
  O ZAP tem buscas extras para isso. Medição: 98 sítios sem a OLX.
- OLX guarda terrenos e sítios em `/imoveis/terrenos/compra/`, fora de `/imoveis/venda/`. Quando a cidade
  acaba, completa com outras: página sem nenhuma cidade da busca encerra a URL.
- Bairros do centro: as coordenadas do Chaves na Mão põem Canaã a ~4 km e Jardim Cambuí a ~6 km do Centro.
  Perguntado ao usuário em 23/12/2026 se saem da lista.
- Agenda (23/12/2026, pedido do usuário): `.github/agenda.py` decide se a rodada acontece (três tentativas por
  janela, a primeira que chega roda) e de quem é a vez na OLX: imóveis na rodada da noite, carros na do dia.
  Publicação (push) não visita a OLX. Teste em `tests/test_agenda.py`.
- Anúncio não visto fica 7 dias (pedido do usuário) e a partir do 3º dia o cartão avisa "Visto há N dias".
- Imovelweb (21/12/2026): 403 em todas as tentativas, inclusive a página do Olinto Alvim: fora. Site novo: `ferramentas/sondar.py`.
- OLX: em 21/12/2026 bloqueou já na 1ª página numa rodada; o site mantém os anúncios por 3 dias.
  Desde 23/12/2026 os imóveis também param no 1º 403/429 da OLX, sem insistir, como os carros.
- Consórcio (21/12/2026): o usuário decidiu CONTINUAR ESCONDENDO anúncios com "consórcio"/"carta de
  crédito" (`palavras_excluir`), mesmo com aviso. Não propor de novo.

## Situação (teste real no Actions em 16/12/2026)
- OLX 663 coletados / 184 no filtro; ZAP 512 / 472; Viva Real 512 / 4 (resto repetido).
- 660 imóveis no site: casa 343, lote 159, apartamento 158. Todas as fontes funcionaram.

## Pendências
- OLX: em 27/12/2026, 1.163 lidos (942 de Sete Lagoas) e 361 no site. Falta saber quanto é filtro e quanto é
  repetido: ver "Lidos agora que passam no filtro" no log da próxima rodada da noite.
- **Token da Meta** (só o dono pode gerar): ver o Cofre. Desde 24/12/2026 o aplicativo está bloqueado pela Meta.
- OLX nos imóveis: recusada em 24 e 25/12, aceita em 26 e 27/12. Causa provável de parte das recusas: o robô de
  carros visitava um perfil de loja na OLX em toda rodada (corrigido em 27/12).
Pergunta em aberto: tirar Canaã e Jardim Cambuí de "perto do centro"?
- Avaliação por imóvel além do preço/m² (estado, documentação) não iniciada.
- Cadastrar sites de imobiliárias de Sete Lagoas em `fontes.imobiliarias.urls`.
