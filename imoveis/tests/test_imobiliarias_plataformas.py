import pytest

from buscador.fontes import imobiliarias
from buscador.fontes.plataformas import imobibrasil, imobzi
from conftest import ClienteFalso, ler


def _nada(*_):
    return None


# ---------- ImobiBrasil (Lago, Inovae, Wanderlei Mendes, Recanto) ----------

def test_imobibrasil_le_a_listagem():
    casa, sem_cidade, apto, chacara = imobibrasil.extrair(ler("imobibrasil.html"), "Inovae Imóveis", "Sete Lagoas")
    assert casa.fonte == "imobiliarias" and casa.id == "inovaeimoveis-4518872" and casa.preco == 195000
    assert casa.url == "https://inovaeimoveis.com.br/imovel/4518872/casa-venda-sete-lagoas-mg-interlagos"
    assert (casa.tipo, casa.quartos, casa.banheiros, casa.vagas, casa.bairro) == ("casa", 1, 1, 4, "Interlagos")
    assert casa.titulo == "Casa 1 quarto - Interlagos" and casa.cidade == "Sete Lagoas"
    assert casa.vendedor == "Inovae Imóveis" and casa.tipo_vendedor == "imobiliaria"
    assert casa.foto == "https://inovaeimoveis.com.br/imagens/imoveis/1.jpeg"
    assert sem_cidade.cidade == "Sete Lagoas" and sem_cidade.bairro == "Nova Serrana" and sem_cidade.quartos == 2
    assert apto.preco == 1680000 and apto.tipo == "apartamento" and apto.area == 120 and apto.bairro == "São Cristóvão"
    assert chacara.tipo == "rural" and chacara.area == 1000 and chacara.bairro == "Residencial Vale Do Sol (Pousada Do Sol)"


def test_imobibrasil_pagina_ate_repetir():
    cliente = ClienteFalso([ler("imobibrasil.html"), ler("imobibrasil.html")])
    imoveis = imobibrasil.coletar(cliente, {"url": "https://inovaeimoveis.com.br/imovel/venda/", "vendedor": "Inovae"}, _nada)
    assert len(imoveis) == 4
    assert cliente.urls == ["https://inovaeimoveis.com.br/imovel/venda/?pag=1", "https://inovaeimoveis.com.br/imovel/venda/?pag=2"]


# ---------- Imobzi (Maria José) ----------

def test_imobzi_le_o_bloco_ng_state():
    casa, apto = imobzi.extrair(ler("imobzi.html"), "https://www.mariajoseimoveis.com/imoveis/venda/sete-lagoas",
                                "Maria José Imóveis", "Sete Lagoas")
    assert casa.id == "mariajoseimoveis-1007" and casa.preco == 599000 and casa.tipo == "casa"
    assert casa.url == "https://www.mariajoseimoveis.com/imovel/casa-3-quartos-dona-dora-sete-lagoas-2-vagas-118m2-code-1007"
    assert (casa.area, casa.quartos, casa.banheiros, casa.vagas, casa.bairro) == (118, 3, 2, 2, "Dona Dora")
    assert casa.titulo == "Casa Bairro Dona Dora - Sete Lagoas" and casa.foto == "https://media.imobzi.com/abc=s0"
    assert apto.tipo == "apartamento" and apto.area == 43 and apto.vendedor == "Maria José Imóveis"


def test_imobzi_pagina_sem_bloco_gera_erro_claro():
    with pytest.raises(imobzi.PaginaInesperada):
        imobzi.extrair("<html></html>", "https://x/", "X", "Sete Lagoas")


# ---------- Detalhes (Bemquerer): listagem com links, dados em cada imóvel ----------

def test_detalhes_abre_cada_imovel_da_listagem_sem_repetir():
    cliente = ClienteFalso([ler("bemquerer_lista.html"), ler("bemquerer_detalhe.html"), ler("bemquerer_detalhe.html")])
    entrada = {"url": "https://www.bemquererimoveis.com.br/secao/venda/casa", "plataforma": "detalhes",
               "detalhes": "/detalhes-imovel/", "vendedor": "Bemquerer Imóveis"}
    imoveis = imobiliarias.coletar(cliente, {"urls": [entrada]}, _nada)
    assert cliente.urls[1:] == ["https://www.bemquererimoveis.com.br/detalhes-imovel/365-casa-venda-carmo-sete-lagoas-mg.html",
                                "https://www.bemquererimoveis.com.br/detalhes-imovel/366-casa-venda-carmo-sete-lagoas-mg.html"]
    casa = imoveis[0]
    assert casa.preco == 790000 and casa.tipo == "casa" and casa.bairro == "Carmo" and casa.quartos == 3
    assert casa.url.endswith("365-casa-venda-carmo-sete-lagoas-mg.html") and casa.vendedor == "Bemquerer Imóveis"


def test_detalhes_respeita_o_limite_de_paginas():
    cliente = ClienteFalso([ler("bemquerer_lista.html"), ler("bemquerer_detalhe.html")])
    entrada = {"url": "https://b.example/lista", "plataforma": "detalhes", "detalhes": "/detalhes-imovel/", "max_detalhes": 1}
    imobiliarias.coletar(cliente, {"urls": [entrada]}, _nada)
    assert len(cliente.urls) == 2


def test_plataforma_desconhecida_explica_o_erro():
    with pytest.raises(RuntimeError, match="nenhum site"):
        imobiliarias.coletar(ClienteFalso(["<html/>"]), {"urls": [{"url": "https://x/", "plataforma": "xyz"}]}, _nada)


def test_titulo_com_caractere_perdido_fica_legivel():
    html = ('<script type="application/ld+json">{"@type": "House", "name": "Venda de casa ? Sete Lagoas ? bairro Interlagos",'
            '"offers": {"price": "320000"}}</script>')
    (casa,) = imobiliarias.extrair(html, "https://www.bemquererimoveis.com.br/detalhes-imovel/545-x.html")
    assert casa.titulo == "Venda de casa - Sete Lagoas - bairro Interlagos" and casa.bairro == "Interlagos"


def test_lote_da_bemquerer_vem_como_land():
    html = ('<script type="application/ld+json">{"@type": "Land", "name": "Venda de Oportunidade - Sete Lagoas", '
            '"offers": {"price": "150000"}}</script>')
    (lote,) = imobiliarias.extrair(html, "https://b.example/detalhes-imovel/1.html")
    assert lote.tipo == "terreno"
