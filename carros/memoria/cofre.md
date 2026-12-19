# Cofre: segurança (só nomes, nunca valores)

- Segredos ficam em github.com/sc633/Claude/settings/secrets/actions:
  `IG_TOKENS` (ou `IG_TOKEN`) e `IG_USER_ID`.
- Nunca pedir nem aceitar token no chat. Se o dono colar um token, avisar que ele foi exposto
  e pedir para revogar e gerar outro (aconteceu uma vez em dez/2026).
- Os logs mascaram o token (`http._segredo_fora`).

## Instagram (Meta)
- Erro atual: "(#10) Application does not have permission for this action".
- Para consertar, o dono precisa:
  1. Gerar um token novo no Graph API Explorer, incluindo a permissão
     `instagram_manage_insights`.
  2. Testar `<IG_USER_ID>?fields=business_discovery.username(bona.motors){username,website}`.
  3. Estender o token e salvar no secret `IG_TOKENS`.
- O token vence por volta de 13/02/2027.
