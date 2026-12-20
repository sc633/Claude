# Garagem: os carros e o gosto do dono

## Orçamento
- Até R$ 60 mil no total: entrada boa e o resto financiado. Pode ser carro usado.

## Favoritos, em ordem de prioridade
1. "The Champions": Fusion, Civic, Bravo
2. Fiorino ("se encontrar, prioridade")
3. Sandero, Logan, Onix, HB20, Gol, Punto, Tracker, Vectra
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

## Pedido em aberto: nota e opinião por carro
- Nota de 0 a 10 com: comparação com a FIPE, km por ano, problemas crônicos do modelo,
  descrição do anúncio e experiência dos donos. Pedido em 15/12/2026, ainda não feito.
- Regra: fato sem fonte não entra.
