import pytest

from buscador.config import ConfigInvalida, carregar, de_dict
from buscador.modelos import Imovel
from buscador.texto import area_de, para_int, tipo_de
from conftest import RAIZ


@pytest.mark.parametrize("valor, esperado", [
    ("R$ 350.000", 350000), ("R$ 245.000,00", 245000), ("380000.00", 380000),
    (450000.0, 450000), ("5 ou mais", 5), (None, None), ("", None), (True, None),
])
def test_para_int(valor, esperado):
    assert para_int(valor) == esperado


@pytest.mark.parametrize("valor, esperado", [
    ("140m²", 140), ("1.200 m2", 1200), ("68 M²", 68), ("120,5", 120), (92, 92),
    (["150"], 150), ([], None), ("0m²", None), (None, None),
])
def test_area_de(valor, esperado):
    assert area_de(valor) == esperado


@pytest.mark.parametrize("textos, esperado", [
    (("Casa 3 quartos com 2 salas",), "casa"),
    (("Chácara com casa e piscina",), "rural"),
    (("Sala comercial no centro",), "comercial"),
    (("Apto 2 qts",), "apartamento"),
    (("Lote 360m²",), "terreno"),
    (("Ótima oportunidade", "Apartamentos"), "apartamento"),
    (("Imóvel bem localizado",), "outro"),
    (("Casarão antigo",), "outro"),  # palavra inteira: "casarao" não é "casa"
])
def test_tipo_de_usa_primeira_palavra_conhecida(textos, esperado):
    assert tipo_de(*textos) == esperado


def test_preco_m2_e_dict():
    imovel = Imovel(fonte="olx", id="1", titulo="Casa", preco=300000, url="u", area=150)
    assert imovel.preco_m2 == 2000
    assert imovel.para_dict()["chave"] == "olx:1" and imovel.para_dict()["preco_m2"] == 2000
    assert imovel.com(area=None).preco_m2 is None


def test_config_do_repositorio_e_valida():
    cfg = carregar(RAIZ / "config.yaml")
    assert cfg.preco_max > cfg.preco_min > 0
    assert "sete lagoas" in cfg.cidades
    assert cfg.favoritos and all(f.nome for f in cfg.favoritos)
    assert {"olx", "zap", "vivareal", "imobiliarias"} <= set(cfg.fontes)


@pytest.mark.parametrize("dados, trecho", [
    ({"busca": {"cidades": ["X"]}}, "preco_max"),
    ({"busca": {"preco_max": 1}}, "cidades"),
    ({"busca": {"preco_max": 1, "cidades": ["X"], "tipos": ["mansao"]}}, "tipo desconhecido"),
    ({"busca": {"preco_max": 1, "cidades": ["X"]}, "favoritos": [{"termos": ["x"]}]}, "nome"),
    ({"busca": {"preco_max": 1, "cidades": "X"}, "favoritos": [{"nome": "A", "termos": 3}]}, "lista de textos"),
])
def test_config_invalida_explica_o_erro(dados, trecho):
    with pytest.raises(ConfigInvalida, match=trecho):
        de_dict(dados)


def test_config_aceita_texto_unico_e_normaliza():
    cfg = de_dict({"busca": {"preco_max": 1, "cidades": "Inhaúma", "tipos": "Casa"},
                   "favoritos": [{"nome": "Centro", "termos": "Centro"}]})
    assert cfg.cidades == ("inhauma",) and cfg.tipos == ("casa",)
    assert cfg.favoritos[0].termos == ("centro",) and cfg.favoritos[0].tipos == ()


def test_olinto_alvim_vem_antes_de_tudo_nas_duas_grafias():
    from buscador import filtros
    cfg = carregar(RAIZ / "config.yaml")
    assert cfg.favoritos[0].nome == "Olinto Alvim"
    for bairro, tipo in (("Olinto Alvin", "casa"), ("OLINTO ALVIM", "apartamento")):
        imovel = Imovel(fonte="zap", id="1", titulo="x", preco=300000, url="u", tipo=tipo,
                        cidade="Sete Lagoas", bairro=bairro, quartos=3)
        assert filtros.favorito_de(imovel, cfg.favoritos) == "Olinto Alvim"
