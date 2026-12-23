import pytest
from conftest import ClienteFalso, ler

from buscador import kabum
from buscador.http import ErroHttp


def test_le_produtos_disponiveis_com_preco_pix_link_e_foto():
    ofertas = kabum.ler_resposta(ler("kabum_garmin165.json"))
    assert len(ofertas) == 5
    primeira = ofertas[0]
    assert primeira.preco == 1880.48  # preço com desconto, não o cheio
    assert primeira.link == "https://www.kabum.com.br/produto/633897/relogio-garmin-forerunner-165-010-02863-21-branco"
    assert primeira.foto.startswith("https://images.kabum.com.br/")
    assert primeira.loja.startswith("KaBuM")
    assert all(o.fonte == "kabum" for o in ofertas)


def test_indisponivel_ou_link_estranho_fica_de_fora():
    texto = ('{"data":[{"id":1,"attributes":{"title":"A","available":false,"price":10,"product_link":"a"}},'
             '{"id":2,"attributes":{"title":"B","available":true,"price":10,"product_link":"javascript:x"}},'
             '{"id":3,"attributes":{"title":"C","available":true,"price":10,"product_link":"c-ok"}}]}')
    assert [o.nome for o in kabum.ler_resposta(texto)] == ["C"]


def test_nada_encontrado_vira_lista_vazia():
    cliente = ClienteFalso([ErroHttp('x: HTTP 404 {"errors":[{"code":"CATALOG_NOT_MATCH"}]}')])
    assert kabum.buscar(cliente, "forma de picolé") == []
    assert "query=forma+de+picol%C3%A9" in cliente.urls[0]


def test_outro_erro_continua_sendo_erro():
    with pytest.raises(ErroHttp):
        kabum.buscar(ClienteFalso([ErroHttp("HTTP 500")]), "x")
