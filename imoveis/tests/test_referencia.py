from buscador import filtros, referencia
from buscador.modelos import Imovel
from conftest import config_base


def _im(id, preco, area, bairro="Centro", tipo="casa", cidade="Sete Lagoas"):
    return Imovel(fonte="olx", id=str(id), titulo="x", preco=preco, url="u", tipo=tipo,
                  cidade=cidade, bairro=bairro, area=area, quartos=3)


def test_compara_com_a_mediana_do_bairro_quando_ha_amostra():
    lista = [_im(1, 300000, 100), _im(2, 300000, 100), _im(3, 300000, 100), _im(4, 210000, 100)]
    dados = {d["id"]: d for d in referencia.anotar(lista)}
    assert dados["4"]["m2_referencia"] == 3000 and dados["4"]["referencia"] == "bairro"
    assert dados["4"]["abaixo_pct"] == 30 and dados["1"]["abaixo_pct"] == 0


def test_bairro_com_pouca_amostra_usa_a_cidade():
    lista = [_im(n, 300000, 100, bairro=f"B{n}") for n in range(5)] + [_im(9, 150000, 100, bairro="Raro")]
    raro = next(d for d in referencia.anotar(lista) if d["id"] == "9")
    assert raro["referencia"] == "cidade" and raro["abaixo_pct"] == 50


def test_sem_amostra_ou_sem_area_fica_sem_referencia():
    lista = [_im(1, 300000, 100), _im(2, 100000, None), _im(3, 50000, 300, tipo="terreno")]
    for d in referencia.anotar(lista):
        assert d["m2_referencia"] is None and d["abaixo_pct"] is None and d["referencia"] == ""


def test_tipos_e_cidades_nao_se_misturam():
    casas = [_im(n, 300000, 100) for n in range(4)]
    lotes = [_im(10 + n, 50000, 100, tipo="terreno") for n in range(4)]
    outra = [_im(20 + n, 100000, 100, cidade="Matozinhos") for n in range(4)]
    assert all(d["abaixo_pct"] == 0 for d in referencia.anotar(casas + lotes + outra))


def test_area_impossivel_para_o_tipo_e_descartada(cfg):
    apto = _im(1, 250000, 58900, tipo="apartamento")
    casa = _im(2, 400000, 180100)
    lote = _im(3, 300000, 20000, tipo="terreno")
    resultado = {i.id: i for i in filtros.aplicar([apto, casa, lote], config_base(tipos=[]))}
    assert resultado["1"].area is None and resultado["2"].area is None
    assert resultado["3"].area == 20000


def _lote(id, preco_m2, bairro, favorito=""):
    return _im(id, preco_m2 * 1000, 1000, bairro=bairro, tipo="terreno").com(quartos=None, favorito=favorito)


def test_terreno_muito_abaixo_da_cidade_perde_o_destaque_e_acusa():
    normais = [_lote(n, 600, f"B{n}") for n in range(8)]
    falsos = [_lote(f"f{n}", 110, "Centro", "Terreno perto do centro") for n in range(4)]
    certo = _lote("ok", 500, "Boa Vista", "Terreno perto do centro")
    limpos = {i.id: i for i in referencia.sem_favorito_duvidoso(normais + falsos + [certo])}
    assert limpos["f0"].favorito == "" and limpos["ok"].favorito == "Terreno perto do centro"
    dado = next(d for d in referencia.anotar(normais + falsos + [certo]) if d["id"] == "f0")
    assert dado["referencia"] == "cidade" and dado["abaixo_pct"] > 60  # não se compara com os outros falsos do bairro


def test_casa_barata_no_bairro_nao_perde_o_destaque():
    casas = [_im(n, 300000, 100, bairro=f"B{n}") for n in range(8)] + [_im(9, 50000, 100).com(favorito="Casa")]
    assert referencia.sem_favorito_duvidoso(casas)[-1].favorito == "Casa"


def test_sitio_nao_entra_na_comparacao_de_preco_por_m2():
    sitios = [_im(n, 300000, 1000 * (n + 1), tipo="rural") for n in range(8)]
    assert all(d["abaixo_pct"] is None and d["m2_referencia"] is None for d in referencia.anotar(sitios))
