import pytest

from buscador.texto import ano_de, normalizar, para_int, slug


@pytest.mark.parametrize("entrada,esperado", [
    ("R$ 45.900", 45900), ("R$ 45.900,00", 45900), ("85.000 km", 85000),
    (58900.0, 58900), (2015, 2015), ("", None), (None, None), (True, None), ("abc", None), ("55900.00", 55900), ("55900.5", 55900), ("1.234.567", 1234567),
])
def test_para_int_converte_formatos_brasileiros(entrada, esperado):
    assert para_int(entrada) == esperado


@pytest.mark.parametrize("entrada,esperado", [
    ("2019/2020", 2020), ("2020.0", 2020), (2015, 2015), ("Gol 1.0 2012", 2012), ("sem ano", None), (None, None),
])
def test_ano_de_extrai_maior_ano_plausivel(entrada, esperado):
    assert ano_de(entrada) == esperado


def test_normalizar_remove_acentos_e_espacos():
    assert normalizar("  Leilão   SÃO ") == "leilao sao"
    assert normalizar(None) == ""


def test_slug():
    assert slug("2.0 LXR 16V Flex") == "2-0-lxr-16v-flex"
