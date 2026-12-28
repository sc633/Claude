# Oficina: o código

## Peças
- `buscador/` (Python 3.12, curl_cffi, PyYAML, pytest). Rodar: `python -m buscador`.
- `buscador/fontes/`:
  - webmotors: API JSON.
  - olx: payload RSC do Next.js (`self.__next_f.push`).
  - mobiauto: `__NEXT_DATA__` → `dealsWithAds`. Pula `type=="ads"`. Paginação `/pagina-N`;
    o site ignora `?page=`.
  - lojas: JSON-LD, AutoCerto ou Mobiauto, conforme a URL.
  - instagram: Graph API v27.0 `business_discovery`.
- `catalogo_lojas.py` junta o catálogo, os perfis do Instagram e os vendedores dos anúncios.
- `historico.py`: o 404 do `anuncios.json` anterior é a primeira execução. Outra falha faz o
  programa sair com código 2 sem publicar nada.
- `site/index.html`: página estática com chips de cidade e a aba Lojas.
- `.github/workflows/carros.yml` (na raiz): cron à meia-noite e ao meio-dia (várias tentativas, o job `agenda` com `.github/agenda.py` deixa rodar
  uma) e o job `manter-agenda`.

## Lições aprendidas
- 27/12: o perfil da CAR7 na OLX era lido pela fonte "lojas" em TODA rodada (até 4 pedidos com 403), furando a
  regra de uma visita por dia. `fontes/lojas.py` agora pula endereços da OLX.
- Regra do dono (23/12): cada aba (carros, imóveis, desejos) tem o seu chat e projeto. Esta sessão
  só mexe em `carros/`. O fluxo `.github/workflows/carros.yml` é compartilhado: não mexer sem pedido.
- OLX uma vez por dia por site (dono, 23/12): carros na rodada do dia, imóveis na da noite; publicação não a
  visita. O 403 numa cidade encerra todas. Opção `--pular FONTE` no programa.
- OLX no GitHub Actions: 403 a partir da página 2 (run de 21/12). Os carros da OLX no site
  vêm em boa parte do histórico (mantidos por 7 dias desde 23/12), não da coleta do dia.
- Anúncio individual do Mobiauto dá 403. As páginas de busca e de estoque funcionam.
- Motos aparecem no estoque de lojas: filtrar por marca e por modelo (`autocerto._e_moto`).
- O `km` 0 no AutoCerto quer dizer "não informado".
- Testes: 135 passando em 22/12/2026.

## Rede desta sessão (ambiente "Claude (busca carros)")
- Hosts liberados: sites das lojas, Mobiauto, sc633.github.io, OLX (que bloqueia mesmo assim).

- Campos de dinheiro e km no site são texto com `class="milhar"`: ler sempre com `lerMilhar(id)`
  (o `type=number` lia "30.000" como 30). Digitar só redesenha após 350 ms (22/12/2026).

## Pontos de restauração (rollback)
- 27/12/2026 (d): branch `claude/backup-site-2026-12-27d` (commit `e9716e8`). Guardada antes de cadastrar a
  imobiliária Ramon Garcias.
- 27/12/2026 (c): branch `claude/backup-site-2026-12-27c` (commit `74c5d08`). Guardada antes das abas Leilão,
  Loteamentos e Na planta (imóveis).
- 27/12/2026 (b): branch `claude/backup-site-2026-12-27b` (commit `7096098`). Guardada antes de parar de visitar
  perfil de loja na OLX.
- 27/12/2026: branch `claude/backup-site-2026-12-27` (commit `aa8a13b`). Guardada antes da calculadora de amortização
  e dos bairros vizinhos do Olinto Alvim (imóveis).
- 26/12/2026: branch `claude/backup-site-2026-12-26d` (commit `08353cc`). Guardada antes de cadastrar mais 5
  imobiliárias. Antes de criar um backup, conferir com `git ls-remote` se o nome está livre.
- 26/12/2026: branch `claude/backup-site-2026-12-26c` (commit `c24e370`). Guardada antes de cadastrar a Alterosa
  Imóveis no site de imóveis.
- 25/12/2026: branch `claude/backup-site-2026-12-25` (commit `9f13794`). Guardada antes de o Instagram parar no
  primeiro erro geral.
- 23/12/2026 (e): `claude/backup-site-2026-12-23e` (`3651116`), ANTES de juntar repetidos e do
  "mostrar mais". (f): `claude/backup-site-2026-12-23f` (`bf21746`), DEPOIS dessas melhorias.
- 23/12/2026: branch `claude/backup-site-2026-12-23` (`4bc0244`), antes da análise do site.
- 23/12/2026 (d): branch `claude/backup-site-2026-12-23d` (commit `80bf89f`). Guardada antes dos novos
  horários, do revezamento da OLX e dos 7 dias de permanência (carros e imóveis).
- 23/12/2026 (c): branch `claude/backup-site-2026-12-23c` (commit `c964c2f`), com as abas
  Terrenos e Sítios. Guardada antes dos sítios até R$ 1 milhão e dos terrenos da OLX.
- 23/12/2026 (b): branch `claude/backup-site-2026-12-23b` (commit `f9647d3`), com a aba
  Terrenos. Guardada antes da aba Sítios.
- 23/12/2026: branch `claude/backup-site-2026-12-23` (commit `e0a33a1`). Guardada antes
  da aba Terrenos nos imóveis.
- 22/12/2026 (h): branch `claude/backup-site-2026-12-22h` (commit `2f4d364`). Guardada antes
  de detalhar cada faixa do financiamento.
- 22/12/2026 (g): branch `claude/backup-site-2026-12-22g` (commit `d64048f`). Guardada antes
  da aba Financiamento nos imóveis.
- 22/12/2026 (f): branch `claude/backup-site-2026-12-22f` (commit `3a107bf`). Guardada antes
  do filtro por nota.
- 22/12/2026 (e): branch `claude/backup-site-2026-12-22e` (commit `94dd46d`). Guardada antes
  de refazer os campos do filtro e da entrada.
- 22/12/2026 (d): branch `claude/backup-site-2026-12-22d` (commit `08ed33c`). Guardada antes
  de completar o cadastro da Stock Car.
- 22/12/2026 (c): branch `claude/backup-site-2026-12-22c` (commit `15fabd1`). Guardada antes
  do agente especialista e dos apelidos da Stock Car.
- 22/12/2026 (b): branch `claude/backup-site-2026-12-22b` (commit `a8e5ddc`). Guardada antes
  de pôr o Palio nos favoritos dos carros.
- 22/12/2026: branch `claude/backup-site-2026-12-22` (commit `f36e157`). Guardada antes
  de os imóveis ganharem o Chaves na Mão.
- 21/12/2026 (j): branch `claude/backup-site-2026-12-21j` (commit `c46df1e`). Guardada antes
  de corrigir o "?" nos títulos da Bemquerer.
- 21/12/2026 (i): branch `claude/backup-site-2026-12-21i` (commit `16f64c9`), com o Olinto Alvim
  no topo. Guardada antes de só atualizar a memória dos imóveis (Imovelweb e consórcio).
- 21/12/2026 (h): branch `claude/backup-site-2026-12-21h` (commit `f9d235b`), imóveis com 5
  imobiliárias. Guardada antes de pôr o Olinto Alvim no topo.
- 21/12/2026 (g): branch `claude/backup-site-2026-12-21g` (commit `a19a22a`), imóveis com as
  imobiliárias. Guardada antes de tirar a Wanderlei Mendes (não publica preço).
- 21/12/2026 (f): branch `claude/backup-site-2026-12-21f` (commit `3eda449`), com OLX parando no
  1º 403. Guardada antes de os imóveis ganharem os sites das imobiliárias.
- 21/12/2026 (e): branch `claude/backup-site-2026-12-21e` (commit `43eea2d`), imóveis só em
  Sete Lagoas com bairros do centro. Guardada antes de subir o teto e tirar o mínimo de quartos.
- 21/12/2026 (d): branch `claude/backup-site-2026-12-21d` (commit `0b3f808`), com a correção
  das fotos do ZAP. Guardada antes de os imóveis ficarem só em Sete Lagoas com bairros do centro.
- 21/12/2026 (c): branch `claude/backup-site-2026-12-21c` (commit `b7fc54c`), com metas e
  nota por carro. Guardada antes da correção das fotos do ZAP/Viva Real nos imóveis.
- 21/12/2026 (b): branch `claude/backup-site-2026-12-21b` (commit `55d3e41`), com nota por
  carro e o botão "ver mais" do financiamento. Guardada antes do plano de mais carros.
- 21/12/2026: branch `claude/backup-site-2026-12-21` (commit `af6016b`), versão estável com
  avisos de repasse nos carros e imóveis revisado. Esta sessão não consegue enviar tags.
- Para voltar: na branch padrão, trazer as pastas `carros` e `imoveis` da branch de backup,
  fazer commit e push. O site se republica sozinho.
