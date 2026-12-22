import json

import pytest

from buscador import filtros, historico
from buscador.config import ConfigInvalida, carregar, de_dict
from buscador.modelos import Anuncio
from conftest import RAIZ


def carro(**campos):
    base = dict(fonte="olx", id="1", titulo="Civic LXR", preco=50000, url="https://x/1",
                cidade="Sete Lagoas", ano=2014, km=90000, marca="Honda", modelo="Civic")
    return Anuncio(**{**base, **campos})


@pytest.mark.parametrize("campos,passa", [
    ({}, True),
    ({"preco": 61000}, False),
    ({"preco": 5000}, False),
    ({"cidade": "Belo Horizonte"}, False),
    ({"cidade": "SETE LAGÔAS"}, True),
    ({"ano": 2005}, False),
    ({"ano": None}, True),
    ({"km": 250000}, False),
    ({"titulo": "Civic de Leilão"}, False),
])
def test_passa_filtros(cfg, campos, passa):
    assert filtros.passa_filtros(carro(**campos), cfg) is passa


def test_favorito_casa_palavra_inteira(cfg):
    assert filtros.favorito_de(carro(titulo="VW Gol 1.0", marca="VW", modelo="Gol"), cfg.favoritos) == "Gol"
    assert filtros.favorito_de(carro(titulo="VW Golf 1.6", marca="VW", modelo="Golf"), cfg.favoritos) == ""
    assert filtros.favorito_de(carro(titulo="Kwid Zen", marca="RENAULT", modelo="Kwid"), cfg.favoritos) == "Renault (outros)"


def test_punto_e_palio_sao_favoritos():
    cfg = carregar(RAIZ / "config.yaml")
    assert filtros.favorito_de(carro(titulo="Fiat Punto 1.4", marca="Fiat", modelo="Punto"), cfg.favoritos) == "Punto"
    assert filtros.favorito_de(carro(titulo="Fiat Palio Weekend", marca="Fiat", modelo="Palio"), cfg.favoritos) == "Palio"


def test_favorito_respeita_limites():
    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["x"]},
                   "favoritos": [{"nome": "Civic", "ano_min": 2015, "preco_max": 40000}]})
    assert filtros.favorito_de(carro(ano=2014), cfg.favoritos) == ""
    assert filtros.favorito_de(carro(ano=2016, preco=45000), cfg.favoritos) == ""
    assert filtros.favorito_de(carro(ano=2016, preco=39000), cfg.favoritos) == "Civic"


def test_aplicar_e_ordenar_poe_favoritos_primeiro(cfg):
    lista = [
        carro(id="a", titulo="Onix LT", marca="Chevrolet", modelo="Onix", preco=30000),
        carro(id="b", titulo="Gol 1.0", marca="VW", modelo="Gol", preco=25000),
        carro(id="c", preco=55000),
        carro(id="c", preco=55000),
        carro(id="d", cidade="Contagem"),
    ]
    resultado = filtros.ordenar(filtros.aplicar(lista, cfg), cfg)
    assert [(a.id, a.favorito) for a in resultado] == [("c", "Civic"), ("b", "Gol"), ("a", "")]


def test_mesclar_marca_novos_e_mudanca_de_preco():
    anterior = {"anuncios": [
        {"chave": "olx:1", "preco": 52000, "primeiro_visto": "2026-12-01"},
        {"chave": "olx:2", "preco": 40000, "primeiro_visto": "2026-12-02", "preco_anterior": 43000},
    ]}
    atuais = [carro(id="1", preco=50000), carro(id="2", preco=40000), carro(id="3")]
    r = {a.id: a for a in historico.mesclar(atuais, anterior, "2026-12-14")}
    assert (r["1"].primeiro_visto, r["1"].preco_anterior) == ("2026-12-01", 52000)
    assert (r["2"].primeiro_visto, r["2"].preco_anterior) == ("2026-12-02", 43000)
    assert (r["3"].primeiro_visto, r["3"].preco_anterior) == ("2026-12-14", None)


def test_carregar_anterior_de_arquivo(tmp_path):
    arq = tmp_path / "a.json"
    arq.write_text(json.dumps({"anuncios": []}))
    assert historico.carregar_anterior(str(arq)) == {"anuncios": []}
    assert historico.carregar_anterior(str(tmp_path / "nao-existe.json")) == {}
    assert historico.carregar_anterior(None) == {}
    (tmp_path / "ruim.json").write_text("{")
    assert historico.carregar_anterior(str(tmp_path / "ruim.json")) == {}


def test_config_do_projeto_e_valida():
    cfg = carregar(RAIZ / "config.yaml")
    assert cfg.preco_max == 60000 and cfg.cidades[0] == "sete lagoas" and "paraopeba" in cfg.cidades
    assert cfg.favoritos[0].nome == "Fusion"


@pytest.mark.parametrize("dados", [
    {"busca": {"cidades": ["x"]}},
    {"busca": {"preco_max": 60000}},
    {"busca": {"preco_max": 60000, "cidades": ["x"]}, "favoritos": [{"termos": ["a"]}]},
])
def test_config_invalida(dados):
    with pytest.raises(ConfigInvalida):
        de_dict(dados)


def test_recentes_nao_vistos_respeita_tolerancia():
    anterior = {"anuncios": [
        {"chave": "olx:1", "fonte": "olx", "id": "1", "titulo": "a", "preco": 1, "url": "u", "ultimo_visto": "2026-12-13"},
        {"chave": "olx:2", "fonte": "olx", "id": "2", "titulo": "b", "preco": 1, "url": "u", "ultimo_visto": "2026-12-01"},
        {"chave": "olx:3", "fonte": "olx", "id": "3", "titulo": "c", "preco": 1, "url": "u", "ultimo_visto": "2026-12-14"},
    ]}
    mantidos = historico.recentes_nao_vistos([carro(id="3")], anterior, "2026-12-14")
    assert [a.chave for a in mantidos] == ["olx:1"]


def test_cidade_curinga_aceita_qualquer_cidade():
    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}})
    assert filtros.passa_filtros(carro(cidade="Prudente de Morais"), cfg)
