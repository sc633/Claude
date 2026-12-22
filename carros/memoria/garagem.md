# Garagem: os carros e o gosto do dono

## Orçamento
- Até R$ 60 mil no total: entrada boa e o resto financiado. Pode ser carro usado.

## Favoritos, em ordem de prioridade
1. "The Champions": Fusion, Civic, Bravo
2. Fiorino ("se encontrar, prioridade")
3. Sandero, Logan, Onix, HB20, Gol, Punto, Palio, Tracker, Vectra
4. Renault em geral. Gosta de hatch. Também citou o "Opus".

## Regiões
- Sete Lagoas é o padrão. O filtro em chips permite somar Matozinhos, Paraopeba,
  Prudente de Morais, Fortuna de Minas e Capim Branco.

## O site mostra
- Foto, preço, km, ano, cidade, fonte e loja. Preço antigo riscado só quando ele baixou.
- Não existe o recurso de ocultar anúncio: o dono não quer (pedido de 15/12/2026).
- Anúncios repetidos em várias fontes viram um só (mesmo vendedor, ano e preço).

## Avisos (sem esconder nada)
- `buscador/avisos.py` marca repasse/consórcio (palavras no título, "42x1390"), preço abaixo
  de 55% da mediana de carros iguais (marca + modelo + ano, mínimo 4) e loja com `alerta`.
- Repasse: o preço anunciado costuma ser só a entrada. Ex.: Onix 2018 com 14.900 + 42x1.390 = R$ 73 mil.

## Nota de 1 a 5 e opinião (feito em 21/12/2026)
- `buscador/avaliacao.py` + `modelos.yaml` (confiabilidade 1-5 e problemas comuns por modelo).
- Nota = confiabilidade do modelo, ajustada por km/ano (8-18 mil normal), mais de 200 mil km,
  idade (>10 e >15 anos), preço x mediana de iguais (<70% é suspeito e tira ponto) e aviso
  (nota no máximo 2). Meio ponto arredonda para baixo: 5 estrelas é raro de propósito.
- Site: estrelas no cartão, "Problemas comuns e opinião" em detalhe, ordem "Melhor nota",
  filtro "Nota mínima" (22/12/2026).
- É opinião de relatos comuns, não laudo: o rodapé avisa para fazer vistoria e consultar recall.
- Modelo novo nos anúncios sem entrada no `modelos.yaml` fica com nota base 3 e sem problemas:
  acrescente o modelo lá.
