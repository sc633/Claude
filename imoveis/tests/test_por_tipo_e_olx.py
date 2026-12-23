"""Limites próprios por tipo de imóvel e leitura da OLX (seções, parada e bloqueio)."""
import json

import pytest

from buscador import filtros
from buscador.config import ConfigInvalida, carregar, de_dict
from buscador.fontes import grupozap, olx
from buscador.http import ErroHttp
from buscador.modelos import Imovel
from conftest import RAIZ, ClienteFalso


def _cfg(**busca):
    return de_dict({"busca": {"preco_max": 600000, "cidades": ["Sete Lagoas"],
                              "por_tipo": {"rural": {"preco_max": 1000000, "cidades": ["Sete Lagoas", "Jequitibá"]}}, **busca}})


def _im(tipo, preco, cidade):
    return Imovel(fonte="zap", id="1", titulo="x", preco=preco, url="u", tipo=tipo, cidade=cidade)


@pytest.mark.parametrize("tipo, preco, cidade, passa", [
    ("rural", 900000, "Sete Lagoas", True), ("rural", 400000, "Jequitiba", True), ("rural", 1000001, "Sete Lagoas", False),
    ("rural", 400000, "Belo Horizonte", False), ("casa", 900000, "Sete Lagoas", False), ("casa", 400000, "Jequitibá", False),
    ("terreno", 100000, "Jequitibá", False), ("casa", 600000, "Sete Lagoas", True),
])
def test_limite_do_sitio_nao_vaza_para_os_outros_tipos(tipo, preco, cidade, passa):
    assert filtros.passa_filtros(_im(tipo, preco, cidade), _cfg()) is passa


def test_regra_por_tipo_herda_o_que_nao_define_e_valida():
    regra = _cfg(por_tipo={"rural": {"preco_max": 900000}}).regra("rural")
    assert regra.preco_max == 900000 and regra.cidades == ("sete lagoas",)
    for ruim in ({"mansao": {}}, {"rural": {"preco_max": "muito"}}):
        with pytest.raises(ConfigInvalida):
            _cfg(por_tipo=ruim)


def test_config_do_site_so_amplia_os_sitios():
    cfg = carregar(RAIZ / "config.yaml")
    assert cfg.preco_max == 600000 and cfg.cidades == ("sete lagoas",)
    assert cfg.regra("casa").cidades == ("sete lagoas",) and cfg.regra("terreno").preco_max == 600000
    assert cfg.regra("rural").preco_max == 1000000 and "jequitiba" in cfg.regra("rural").cidades


def test_busca_do_zap_com_faixa_de_preco_propria():
    url = grupozap.url_api("zap", {"cidade": "Sete Lagoas", "preco_min": 600001, "preco_max": 1000000}, 1,
                           {"preco_min": 50000, "preco_max": 600000})
    assert "priceMin=600001" in url and "priceMax=1000000" in url


def _pagina(*ads):
    lista = [{"listId": n, "subject": "Lote", "price": "R$ 100.000", "url": f"https://olx/{n}", "category": "Terrenos",
              "locationDetails": {"municipality": cidade, "uf": "MG"}} for n, cidade in ads]
    return '<script id="__NEXT_DATA__" type="application/json">' + json.dumps({"ads": lista}) + "</script>"


def test_olx_para_quando_so_sobram_outras_cidades():
    cliente = ClienteFalso([_pagina((1, "Sete Lagoas"), (2, "Betim")), _pagina((3, "Betim")), _pagina((4, "Betim"))])
    imoveis = olx.coletar(cliente, {"urls": ["https://olx/a"], "paginas": 9, "cidades": {"sete lagoas"}}, lambda *_: None)
    assert len(cliente.urls) == 2 and [i.id for i in imoveis] == ["1", "2", "3"]


def test_olx_bloqueada_para_tudo_sem_insistir():
    cliente = ClienteFalso([_pagina((1, "Sete Lagoas")), ErroHttp("HTTP 403"), _pagina((2, "Sete Lagoas"))])
    imoveis = olx.coletar(cliente, {"urls": ["https://olx/a", "https://olx/b"], "paginas": 5}, lambda *_: None)
    assert [i.id for i in imoveis] == ["1"] and len(cliente.urls) == 2
    assert all(c["parar_em"] == {403, 429} for c in cliente.cabecalhos)


def test_olx_url_com_teto_proprio():
    cliente = ClienteFalso([_pagina()])
    olx.coletar(cliente, {"urls": [{"url": "https://olx/s", "preco_max": 1000000}], "preco_min": 50000, "preco_max": 600000}, lambda *_: None)
    assert cliente.urls == ["https://olx/s?ps=50000&pe=1000000"]
