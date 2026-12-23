# Quadro: o que fazer

## Metas (definidas com o dono em 21/12/2026)

### Meta 1, a principal: mais carros novos
- [~] 1.1 OLX: bloqueia o robô (403) a partir da página 2 no GitHub Actions; no último run veio só
      a página 1 de Sete Lagoas (50 anúncios). Ir mais devagar só na OLX e não disputar com a busca
      de imóveis. Não contornar bloqueio (sem proxy, sem trocar IP).
      21/12: 403 da OLX agora encerra na hora (sem 3 novas tentativas). Falta confirmar o
      parâmetro de ordenação "mais recentes" olhando a página salva (não chutar parâmetro).
      23/12: feito o revezamento com os imóveis (uma visita por dia cada) e a parada total no 1º 403.
- [~] 1.2 Sites de lojas com 0 carros: Lagoa Chevrolet, Recreio VW, Via Mondo, Akka, Carmo, PA,
      MotorSete. Descobrir a plataforma de cada um e escrever o leitor onde a leitura é permitida.
      21/12: Carmo consertada (AutoCerto com pasta /setelagoas/: 50 carros). PA já vem pelo Mobiauto.
      Akka só tem 0 km caro. MotorSete é RevendaMais (bloqueia robô). Lagoa monta a lista no
      navegador (precisa achar a API). Via Mondo: liberar www.viamondofiat.com.br. Recreio: grupo Carlider.
- [ ] 1.3 Mobiauto: conferir se 12 páginas cobrem o estoque todo até R$ 60 mil.
- [ ] 1.4 Webmotors: incluir as cidades vizinhas.
- [ ] 1.5 Fontes novas: avaliar Seminovos BH, iCarros e UsadosBR (se a leitura é permitida).

### Meta 2: Instagram como base das lojas
- [ ] 2.1 Token Meta: o dono gera um token com `instagram_manage_insights` (passos no Cofre).
      Destrava os posts e a leitura automática da bio (site da loja).
- [ ] 2.2 Sem esperar o token: para cada loja, achar site, perfil OLX, Webmotors ou Mobiauto
      (busca na web e bio) e cadastrar em `lojas.yaml`, para o robô ler o estoque.

### Meta 3: site sempre em dia
- [ ] 3.1 Depois de cada envio, conferir se o deploy terminou e se o site no ar tem a mudança.

### Ainda abertos
- [ ] Stock Car Veículos: conseguir com o dono o Instagram, site ou perfil OLX e pôr no `lojas.yaml`.
- [x] 22/12: Palio nos favoritos, logo depois do Punto (que já estava), a pedido do dono.
- [ ] Manter `modelos.yaml` em dia com os modelos que aparecerem nos anúncios.
- [ ] Achar Instagram e site das 9 lojas descobertas (lista na Vitrine). Faz parte da 2.2.

## Sempre (missão permanente)
- [ ] Comparar os vendedores do `anuncios.json` publicado com `lojas.yaml` e cadastrar as lojas novas.
- [ ] Conferir se cada fonte ainda traz carros (último run do workflow `carros.yml`).
- [ ] Procurar fontes novas de anúncios, só onde a leitura é permitida.

## Análise de 23/12/2026 (site no ar, dados de 22/12 22:46)
Erros:
- [x] E1 Repetidos (23/12, 430 → 404): 24 carros aparecem 2x (mesmo modelo, ano, preço e km). A OLX não traz o nome
      da loja, então o anúncio da loja na OLX não se junta ao da Webmotors/site (11 olx+webmotors,
      9 olx+lojas, 3 olx+mobiauto). Juntar também por marca+modelo+ano+preço+km quando há km.
- [x] E2 Agenda (feito pela outra sessão em 23/12: meia-noite e meio-dia): o GitHub roda o cron atrasado e pula horários. O das 07h41 não roda há dias;
      na prática são 2 publicações por dia, com 1 a 5 h de atraso. Último dado: 22/12 22:46.
- [-] E3 Publicação lenta (o dono prefere não mexer no fluxo compartilhado; cada aba é de um chat): 23 a 45 min por run, porque carros, imóveis e desejos rodam no mesmo
      job. Carros prontos em ~8 min esperam os outros. Falha de outro projeto atrasa os carros.
- [ ] E4 Instagram: código 10 em todas as 21 contas, a cada run (token sem a permissão certa).
- [x] E5 Renault Carmo (23/12: juntada com a Carmo Seminovos, a pedido do dono): aparece com 0 carros; os carros estão em "Carmo Seminovos" (mesmo grupo).
- [ ] E6 22 carros com km impossível para a idade (já avisados no cartão).
Melhorias:
- [x] M1 Mostrar 30 carros por vez com "mostrar mais" (hoje 372 cartões, página de 198 mil px).
- [x] M2 Aviso do Instagram fora do ar aparece sempre no topo: trocar por nota discreta.
- [x] M3 Prévia no WhatsApp (og.png): falta descrição e imagem (meta description, og:image).
- [ ] M4 Lojas: 20 das 45 com 0 carros; 7 concessionárias sem link nenhum (Antonauto, Automark,
      CredH, Hyundai Tecar, Nissan Orient, Renault Carmo, Toyota Osaka). Faz parte da 2.2.
- [ ] M5 Fonte nova: Chaves na Mão já funciona nos imóveis; verificar a seção de carros.
- [ ] M6 Favoritos sem nenhum carro: Fusion, Fiorino, Tracker (Civic só 1).
Bom: 0 erros de JavaScript, abre em ~2 s, OLX voltou a trazer 482 anúncios, 1 só carro sem foto.

## Ideias
- Avisar quando aparecer um favorito barato.
- Mostrar no site há quantos dias o carro está anunciado.
