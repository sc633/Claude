from buscador import avisos
from buscador.modelos import Anuncio


def _a(i, preco, titulo="Chevrolet Onix LT 1.0", vendedor="", ano=2018):
    return Anuncio(fonte="olx", id=str(i), titulo=titulo, preco=preco, url="u",
                   marca="Chevrolet", modelo="Onix LT 1.0", ano=ano, vendedor=vendedor)


def test_avisa_repasse_quando_titulo_fala_de_consorcio_ou_parcelas():
    for titulo in ("Onix repasse consórcio", "Onix entrada 14.900", "Onix 42x1390", "Onix 42 x R$ 1390"):
        assert avisos.marcar([_a(1, 14900, titulo)], [])[0].aviso == avisos.REPASSE, titulo


def test_nao_avisa_tracao_4x2_nem_carro_comum():
    assert avisos.marcar([_a(1, 55000, "Renault Duster 1.6 4X2 16V")], [])[0].aviso == ""


def test_avisa_preco_muito_abaixo_dos_carros_iguais():
    lista = [_a(i, p) for i, p in enumerate([55000, 56000, 54000, 57000])] + [_a(9, 15000)]
    marcados = {a.id: a.aviso for a in avisos.marcar(lista, [])}
    assert marcados["9"] == avisos.MUITO_BARATO
    assert marcados["0"] == ""


def test_alerta_da_loja_vale_para_todos_os_anuncios_dela():
    catalogo = [{"nome": "CredH", "apelidos": ["credh"], "alerta": "Cuidado: repasse"}]
    assert avisos.marcar([_a(1, 50000, vendedor="CredH")], catalogo)[0].aviso == "Cuidado: repasse"


def test_marcar_nao_altera_os_originais():
    original = _a(1, 14900, "Onix repasse")
    avisos.marcar([original], [])
    assert original.aviso == ""
