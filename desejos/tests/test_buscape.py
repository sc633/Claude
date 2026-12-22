from conftest import ClienteFalso, ler

from buscador import buscape


def test_le_todos_os_cartoes_da_pagina_real():
    ofertas = buscape.ler_pagina(ler("buscape_picole.html"))
    assert len(ofertas) == 27
    assert all(o.preco > 0 for o in ofertas)
    assert all(o.link.startswith("https://www.buscape.com.br/") for o in ofertas)


def test_cartao_com_loja_traz_nome_preco_loja_e_foto():
    ofertas = buscape.ler_pagina(ler("buscape_picole.html"))
    magalu = next(o for o in ofertas if o.loja == "Magazine Luiza")
    assert "Picolé" in magalu.nome or "picolé" in magalu.nome.lower()
    assert magalu.foto.startswith("https://image.zst.com.br/")


def test_cartao_de_produto_sem_loja_vira_varias_lojas_e_link_absoluto():
    ofertas = buscape.ler_pagina(ler("buscape_picole.html"))
    produto = ofertas[0]
    assert produto.loja in {"Várias lojas"} or produto.loja.endswith("lojas")
    assert produto.link.startswith("https://www.buscape.com.br/")


def test_preco_com_milhar():
    assert buscape.preco_de("R$ 1.299,90") == 1299.90
    assert buscape.preco_de("sem preço") is None


def test_cartao_sem_preco_e_ignorado():
    pagina = 'x data-testid="product-card" href="/p"><h2 data-testid="product-card::name">Nome</h2>'
    assert buscape.ler_pagina(pagina) == []


def test_link_que_nao_e_https_e_descartado():
    pagina = ('x data-testid="product-card" href="javascript:alert(1)"><h2 data-testid="product-card::name">N</h2>'
              '<div data-testid="product-card::price"><strong>R$ 10,00</strong></div>')
    assert buscape.ler_pagina(pagina) == []


def test_buscar_monta_url_e_usa_o_zoom_quando_pedido():
    cliente = ClienteFalso([ler("buscape_picole.html")])
    ofertas = buscape.buscar(cliente, "forma picolé", "zoom")
    assert cliente.urls == ["https://www.zoom.com.br/search?q=forma+picol%C3%A9"]
    assert ofertas and all(o.fonte == "zoom" for o in ofertas)
