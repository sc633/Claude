# Cofre: segurança (só nomes, nunca valores)

- Segredos ficam em github.com/sc633/Claude/settings/secrets/actions:
  `IG_TOKENS` (ou `IG_TOKEN`) e `IG_USER_ID`.
- Nunca pedir nem aceitar token no chat. Se o dono colar um token, avisar que ele foi exposto
  e pedir para revogar e gerar outro (aconteceu uma vez em dez/2026).
- Os logs mascaram o token (`http._segredo_fora`).

## Instagram (Meta)
- 26/12/2026: app NOVO "Vitrine 7L" (ID 1170346408937609, tipo Empresa, modo desenvolvimento), Página
  nova "Vitrine 7L" ligada ao Instagram @arquivosfinanceiro. App Empresa usa "Configurações" do
  Login do Facebook para Empresas (não a lista de permissões do Explorer) e pede acesso avançado em
  public_profile, que exige URL de política de privacidade: https://sc633.github.io/Claude/privacidade.html
  (exclusão de dados: mesmo endereço com #exclusao). Plano B: usuário do sistema no business.facebook.com.
- 26/12/2026: o erro MUDOU para "API access blocked" (código 200, subcódigo 5258005) no run
  agendado de 26/12 09:04 UTC. Bloqueio do aplicativo pela Meta, não só permissão. Causas possíveis
  (não confirmadas): app restrito/inativo, verificação anual de uso de dados pendente, ou conta
  do administrador com restrição. Guia passo a passo dado ao dono em 26/12.
- 24/12/2026 à tarde: o erro mudou para "API access blocked" (código 200, subcódigo 5258005): a Meta bloqueou o
  aplicativo inteiro. Relatos de outros desenvolvedores: trava da conta de desenvolvedor, que sai ao confirmar a
  conta em developers.facebook.com. Fazer isso ANTES de gerar outro token. O robô agora para no 1º erro geral.
- Facebook: ler Página de terceiros pede "Page Public Content Access" (análise do app e verificação de empresa
  pela Meta). O token do Instagram não basta.
- Erro atual: "(#10) Application does not have permission for this action", em todas as contas.
- ATENÇÃO: `instagram_manage_insights` foi suposição (não confirmada na documentação).
  `business_discovery` só funciona na API com Login do Facebook (graph.facebook.com), com a conta
  do dono Business/Criador ligada a uma Página. Conferir as permissões do token no Depurador de
  Token da Meta antes de gerar outro.
- Para consertar, o dono precisa:
  1. Gerar um token novo no Graph API Explorer, incluindo a permissão
     `instagram_manage_insights`.
  2. Testar `<IG_USER_ID>?fields=business_discovery.username(bona.motors){username,website}`.
  3. Estender o token e salvar no secret `IG_TOKENS`.
- O token vence por volta de 13/02/2027.
