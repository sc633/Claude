# Vitrine: as lojas

O catálogo fica em `carros/lojas.yaml` (44 lojas em 18/12/2026). Cada `apelidos` liga a loja
ao nome que aparece nos anúncios. Vendedor sem cadastro aparece na aba Lojas mesmo assim.

## Como cada loja entra no site
- **AutoCerto** (lido em `/Veiculos`, motos descartadas): LM, HS, M7, Tales, Bona, Carmo.
- **Carmo** (AutoCerto em `/setelagoas/`): links com a pasta da unidade, lidos desde 21/12/2026.
- **Estoque no Mobiauto** usado como site: Porto, L-Box (só motos, 0 carros), Imperium, Center Car.
- **Bloqueiam robôs** (AWS WAF da RevendaMais, não contornar): site da Porto (creditarveiculos)
  e da Centro. Os carros delas chegam pela OLX e pelo Mobiauto.
- **OLX bloqueia este servidor** com erro 403. No GitHub Actions funciona. A busca da OLX não
  mostra o nome da loja.
- Óptima: só carro de luxo, fora da faixa de preço.
- CAR7: o link é o perfil da OLX.

## Regras
- Carmo: "Carmo Renault e Seminovos" é uma loja só (concessionária Renault + seminovos), desde
  23/12/2026, a pedido do dono. Apelidos cobrem os dois nomes antigos.
- CredH: especialista em repasse de consórcio (aviso do dono em 20/12/2026). Tem `alerta` no
  `lojas.yaml`; o campo `alerta` aparece no cartão da loja e em todos os anúncios dela.
- Sempre olhar a bio do Instagram: o site costuma estar lá (caso da Bona).
- Loja fora do ramo de carros sai da lista (All Men é loja de roupa, saiu em 15/12/2026).
- Removidas por falta de informação: Danilo, Offício (16/12/2026).
- Fora da região, não cadastrar: Imperial Veículos (Caeté), HS Curvelo, VS Motos.

## Falta o link do estoque
- Stock Car (pedido do dono, 22/12/2026): filial nova da Stock Car de Curvelo, 0 carros. O
  Facebook é da matriz. O estoque no iCarros (id 2408119) e no NaPista é de Curvelo: não pôr como
  site, porque o leitor marcaria os carros como de Sete Lagoas. Falta o Instagram ou estoque da
  filial. A "Stock Car" da Webmotors é de Guarulhos (SP): não usar.

## Descobertas sem endereço (18/12/2026)
- Seven Car, Via Real, Rafa, Minas Car, CredCerto, Wagner Emídio (aparece só pelo nome da
  empresa no registro): Sete Lagoas. 424 e Ela: Matozinhos. VT: Paraopeba.
- Falta: Instagram e site delas, e o nome de fachada da Wagner Emídio.
- Imperium tem OLX. Falta o link do perfil (o dono pode mandar: olx.com.br/perfil/...).
