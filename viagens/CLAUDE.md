# Viagens saindo de BH (memória do projeto)

Leia antes de mexer. Atualize ao final de cada sessão.

## Pedidos do dono (23/12/2026)
- Ordem das categorias: avião, ônibus, trem, separadas no site. Trem com ícone minimalista.
- Trem só BH–Vitória, que é a viagem que o dono quer fazer: fica em destaque.
- Preço sempre de ida e volta, em todas as categorias (pedido de 28/12/2026).
- Avião: Navegantes (Balneário Camboriú), Gramado e Canela, Porto Seguro.
- Ônibus: pouco tempo de viagem. Cidades mineiras, Rio e São Paulo, em forma de guia.
- O dono gosta de sugestões de roteiro. No trem quer Vitória, Vila Velha e as paradas do caminho.
- Toda cidade tem foto (Wikimedia Commons ou Pexels), com autor e licença no site.
- Depois (ideias dele): roteiros nos outros destinos, restaurantes e hospedagens escolhidos.
  Hoje só há atalhos para o Google Maps.
- Depois: pacotes de sites e do Instagram.

## Regras
- `confirmado: true` só para preço lido na página de venda. Nunca inventar preço.
- Não contornar proteção anti-robô.
- Falha aqui nunca pode impedir a publicação de carros, imóveis e desejos.

## Pendências
- Avião: média de Kayak, Momondo e Mundi (são do mesmo grupo; falta uma fonte independente).
  O dono não quer o Google e pediu pelo menos 3 fontes com média. Google Voos, Azul, Decolar e
  Trip.com barram robôs: não contornar.
- Buser: soma ida e volta com datas que combinam. Se a rota só mostra o próximo dia (Rio, São Paulo),
  consulta sexta a domingo, duas semanas à frente, com `?ida=AAAA-MM-DD`.
- Ônibus: a ClickBus recusa robôs (403). Ouro Preto, São João del-Rei e Serra do Cipó
  seguem com preço de pesquisa, e a volta é estimada como o dobro da ida (`estimado: true`).
- Trem: tarifa e horários exatos não aparecem em texto no site da Vale, só no login de compra.
- Guardar histórico de preços.
