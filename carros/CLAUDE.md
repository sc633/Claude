# Palácio da memória: busca de carros em Sete Lagoas

Você está no **portão**. Este arquivo é lido em toda sessão: tem só as regras de ouro e o mapa.
O resto mora nas salas, em `memoria/`. Abra só a sala do assunto da vez.

## Regras de ouro (valem sempre)
1. Responder em português (Brasil).
2. Objetivo: site https://sc633.github.io/Claude/ com carros usados em Sete Lagoas e região até
   R$ 60 mil, atualizado 2x/dia (meia-noite e meio-dia). Favoritos: Fusion, Civic, Bravo > Fiorino > Sandero, Logan,
   Onix, HB20, Gol, Punto, Palio, Tracker, Vectra, Renault.
3. Missão permanente, nas palavras do dono: "Voce deve buscar sempre aperfeiçoar esse site.
   Buscar novos pots, novos anuncios. Prucurar lojas de sete lagoas!"
4. Segredos nunca no chat nem no código. Nunca contornar bloqueio anti-robô.
5. Push na branch `claude/github-mobile-setup-9owc69` publica o site (autorizado pelo dono).
6. Antes de QUALQUER atualização: pensar, planejar (escrever no Quadro) e guardar a última versão
   numa branch `claude/backup-site-AAAA-MM-DD[letra]` (registre na Oficina). Só então mudar.
   Depois de publicar, confirmar que o site no ar tem a mudança (o deploy leva alguns minutos).

## Mapa do palácio
| Sala | Arquivo | Abra quando… |
|---|---|---|
| Garagem | `memoria/garagem.md` | o assunto for carros, filtros, favoritos, nota por carro |
| Vitrine | `memoria/vitrine.md` | o assunto for lojas: cadastro, sites, Instagram, quem bloqueia |
| Oficina | `memoria/oficina.md` | for mexer no código, nas fontes ou no workflow |
| Cofre | `memoria/cofre.md` | envolver token, Meta API, GitHub Secrets ou segurança |
| Quadro | `memoria/quadro.md` | for decidir o que fazer agora (pendências e ideias) |
| Diário | `memoria/diario.md` | quiser saber o que já foi feito e quando |

## Ritual de cada sessão
- **Ao entrar:** leia o Quadro e as 3 últimas entradas do Diário.
- **Ao aprender algo duradouro:** guarde na sala certa, em uma linha, com a data.
- **Ao sair:** escreva uma entrada no Diário (data, o que fez, o que ficou pendente),
  atualize o Quadro, rode `python -m pytest -q` em `carros/`, depois faça commit e push.
- Cada sala tem no máximo cerca de 80 linhas. Se passar disso, resuma o que é antigo.
