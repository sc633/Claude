import json

import pytest

from buscador.fontes import chavesnamao as cnm
from buscador.http import ErroHttp
from conftest import ClienteFalso

CIDADE = "https://www.chavesnamao.com.br/casas-a-venda/mg-sete-lagoas/"


def _oferta(codigo, tipo="casa", **casa):
    return {"@type": "Offer", "name": "Casa com 2 quartos à venda no Alvorada, Sete Lagoas ", "price": "290000",
            "url": f"https://www.chavesnamao.com.br/imovel/{tipo}-a-venda-2-quartos-mg-sete-lagoas-alvorada-75m2-RS290000/id-{codigo}/",
            "itemOffered": {"numberOfBedrooms": 2, "numberOfBathroomsTotal": 1, "floorSize": {"unitText": "75m²"},
                            "address": {"addressLocality": "Alvorada", "addressRegion": "Sete Lagoas, MG"},
                            "image": "https://www.chavesnamao.com.br/f.jpg", **casa},
            "offeredBy": {"name": "PROLAR IMÓVEIS"}}


def _pagina(ofertas, total, links=()):
    dados = {"@type": "RealEstateListing", "offers": {"numberOfItems": total, "itemListElement": ofertas}}
    return (f'<script type="application/ld+json">{json.dumps(dados)}</script>'
            + "".join(f'<a href="{link}">x</a>' for link in links))


def test_le_os_dados_do_imovel():
    (casa,), total = cnm.extrair(_pagina([_oferta(1)], 192))
    assert total == 192 and casa.chave == "chavesnamao:1" and casa.preco == 290000 and casa.tipo == "casa"
    assert (casa.cidade, casa.estado, casa.bairro) == ("Sete Lagoas", "MG", "Alvorada")
    assert (casa.area, casa.quartos, casa.banheiros) == (75, 2, 1)
    assert casa.titulo == "Casa com 2 quartos à venda no Alvorada, Sete Lagoas"
    assert casa.vendedor == "PROLAR IMÓVEIS" and casa.tipo_vendedor == "imobiliaria"


def test_tipo_vem_do_endereco_da_pagina():
    assert cnm.converter(_oferta(1, tipo="apartamento")).tipo == "apartamento"


def test_oferta_sem_preco_ou_codigo_e_ignorada():
    assert cnm.converter({**_oferta(1), "price": None}) is None
    assert cnm.converter({**_oferta(1), "url": "https://x/"}) is None


def test_segue_so_paginas_filhas_sem_interrogacao():
    base = "/casas-a-venda/mg-sete-lagoas/"
    html = _pagina([], 0, [base + "centro/", base + "?pg=2", "/casas-a-venda/mg/", base + "centro/", "/admin/"])
    assert cnm.paginas_ligadas(html, CIDADE) == [CIDADE + "centro/"]


def test_para_quando_juntou_o_total():
    cliente = ClienteFalso([_pagina([_oferta(1)], 2, ["/casas-a-venda/mg-sete-lagoas/centro/",
                                                      "/casas-a-venda/mg-sete-lagoas/jk/"]),
                            _pagina([_oferta(1), _oferta(2)], 2)])
    achados = cnm.coletar(cliente, {"urls": [CIDADE]}, lambda *_: None)
    assert sorted(i.id for i in achados) == ["1", "2"] and cliente.urls == [CIDADE, CIDADE + "centro/"]


def test_respeita_o_limite_de_paginas():
    links = [f"/casas-a-venda/mg-sete-lagoas/b{n}/" for n in range(9)]
    cliente = ClienteFalso([_pagina([_oferta(n)], 99, links) for n in range(9)])
    cnm.coletar(cliente, {"urls": [CIDADE], "paginas": 3}, lambda *_: None)
    assert len(cliente.urls) == 3


def test_bloqueio_para_sem_insistir_e_guarda_o_que_veio():
    links = ["/casas-a-venda/mg-sete-lagoas/a/", "/casas-a-venda/mg-sete-lagoas/b/"]
    cliente = ClienteFalso([_pagina([_oferta(1)], 9, links), ErroHttp("HTTP 403")])
    assert len(cnm.coletar(cliente, {"urls": [CIDADE]}, lambda *_: None)) == 1
    assert len(cliente.urls) == 2 and cliente.cabecalhos[0]["parar_em"] == {403, 429}


def test_bloqueio_na_primeira_pagina_vira_erro_da_fonte():
    with pytest.raises(ErroHttp):
        cnm.coletar(ClienteFalso([ErroHttp("HTTP 403")]), {"urls": [CIDADE]}, lambda *_: None)
    with pytest.raises(cnm.PaginaInesperada):
        cnm.extrair("<html></html>")


def test_area_e_vagas_vem_do_bloco_do_mapa_quando_faltam():
    previa = json.dumps({"listingPreview": {"id": 1, "area": "87", "garages": 2}}, separators=(",", ":")).replace('"', '\\"')
    (casa,), _ = cnm.extrair(_pagina([_oferta(1, floorSize=None)], 1) + f"<script>{previa}</script>")
    assert casa.area == 87 and casa.vagas == 2


def test_pagina_repetida_sem_area_nao_apaga_a_area():
    filha = "/casas-a-venda/mg-sete-lagoas/centro/"
    cliente = ClienteFalso([_pagina([_oferta(1)], 9, [filha]), _pagina([_oferta(1, floorSize=None)], 9)])
    (casa,) = cnm.coletar(cliente, {"urls": [CIDADE]}, lambda *_: None)
    assert casa.area == 75
