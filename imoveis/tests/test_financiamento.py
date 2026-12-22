"""Regras de financiamento do site (site/financiamento-regras.js), rodadas no Node."""
import json
import shutil
import subprocess

import pytest

from conftest import RAIZ

REGRAS = RAIZ / "site" / "financiamento-regras.js"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
BASE = {"valor": 320000, "renda": 8000, "entrada": 64000, "cotista": False, "temImovel": False,
        "prazo": 360, "sistema": "sac", "novas": False}


def _js(expressao, **perfil):
    codigo = (f"const F = require({json.dumps(str(REGRAS))}); const p = {json.dumps({**BASE, **perfil})};"
              f"const L = (id) => F.avaliar(F.LINHAS.find((l) => l.id === id), p);"
              f"console.log(JSON.stringify({expressao}))")
    feito = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True)
    return json.loads(feito.stdout)


@pytest.mark.parametrize("renda, cotista, taxa", [
    (2160, True, 4.25), (2160, False, 4.75), (2160.01, False, 5.00), (3000, True, 4.75), (3500, False, 5.50),
    (4000, False, 6.00), (5000, True, 6.50), (5000.01, True, 7.66), (9600, False, 8.16),
])
def test_taxa_do_mcmv_segue_a_tabela_do_ministerio(renda, cotista, taxa):
    assert _js("L('mcmv').taxa", renda=renda, cotista=cotista) == taxa


def test_taxas_novas_de_17_12_so_quando_pedidas():
    assert _js("[L('mcmv').taxa, L('classe-media').taxa]", renda=7000) == [8.16, 10]
    assert _js("[L('mcmv').taxa, L('classe-media').taxa]", renda=7000, novas=True) == [7.5, 9]
    assert _js("L('mcmv').taxa", renda=9000, novas=True) == 8.16  # só até R$ 7.600
    assert _js("L('classe-media').taxa", renda=12500, novas=True) == 10  # só até R$ 11.600


def test_teto_do_imovel_depende_da_renda():
    assert _js("L('mcmv').teto", renda=4500) == 235000
    assert _js("L('mcmv').teto", renda=4500, novas=True) == 250000
    assert _js("L('mcmv').teto", renda=6000) == 400000
    assert "acima do teto" in _js("L('mcmv').impedimentos", renda=4500)[0]


@pytest.mark.parametrize("linha, sistema, cota", [
    ("mcmv", "sac", .8), ("classe-media", "sac", .6), ("classe-media", "price", .6),
    ("pro-cotista", "sac", .5), ("sbpe", "sac", .8), ("sbpe", "price", .7),
])
def test_cota_para_imovel_usado_no_sudeste(linha, sistema, cota):
    r = _js(f"L('{linha}')", sistema=sistema, cotista=True)
    assert r["cota"] == cota and r["entradaMinima"] == pytest.approx(320000 * (1 - cota))


def test_quem_nao_pode_em_cada_linha():
    assert _js("L('mcmv').impedimentos.length", renda=9601) == 1
    assert _js("L('classe-media').impedimentos.length", renda=13001) == 1
    assert _js("L('pro-cotista').impedimentos.length", cotista=False) == 1
    assert _js("L('pro-cotista').impedimentos.length", cotista=True, renda=12001) == 1
    assert _js("[L('mcmv'), L('classe-media'), L('sbpe')].map((r) => r.impedimentos.length)", temImovel=True) == [1, 1, 0]


def test_parcela_sac_e_price_conferidas_a_mao():
    # R$ 256 mil em 360 meses a 1% ao mês: 711,11 + 2.560 na 1ª; Price = 2.633,25.
    sac = _js("F.parcelas(256000, 0.01, 360, 'sac')")
    assert sac["primeira"] == pytest.approx(3271.11, abs=.01) and sac["ultima"] == pytest.approx(718.22, abs=.01)
    assert sac["total"] == pytest.approx(256000 + .01 * 256000 * 361 / 2)
    assert _js("F.parcelas(256000, 0.01, 360, 'price').primeira") == pytest.approx(2633.25, abs=.01)
    assert _js("F.parcelas(1200, 0, 12, 'price').primeira") == 100


def test_taxa_nominal_divide_por_12_e_efetiva_compoe():
    assert _js("F.taxaMensal(12, 'nominal')") == pytest.approx(.01)
    assert (1 + _js("F.taxaMensal(11.49, 'efetiva')")) ** 12 == pytest.approx(1.1149)


def test_entrada_exata_basta_e_entrada_menor_acusa_o_que_falta():
    assert _js("L('mcmv').faltaEntrada") == 0
    r = _js("L('classe-media')")
    assert r["faltaEntrada"] == pytest.approx(64000) and not r["cabe"] and r["financiado"] == pytest.approx(192000)


@pytest.mark.parametrize("sistema", ["sac", "price"])
def test_compra_maxima_respeita_renda_entrada_e_teto(sistema):
    for linha in ("mcmv", "classe-media", "sbpe"):
        maximo = _js(f"L('{linha}').compraMaxima", sistema=sistema, entrada=100000)
        assert maximo > 0
        assert _js(f"L('{linha}').cabe", sistema=sistema, entrada=100000, valor=maximo)
        assert not _js(f"L('{linha}').cabe", sistema=sistema, entrada=100000, valor=maximo + 2000)


def test_comparacao_poe_na_frente_o_que_cabe_com_menor_taxa():
    ordem = _js("F.comparar(p).map((r) => [r.id, r.cabe])", renda=9000, entrada=160000, cotista=True)
    assert ordem[0] == ["mcmv", True] and [c for _, c in ordem] == sorted((c for _, c in ordem), reverse=True)
    assert _js("F.comparar(p).at(-1).impedimentos.length", temImovel=True) > 0


def test_pagina_carrega_as_regras_e_o_build_copia(tmp_path):
    html = (RAIZ / "site" / "index.html").read_text(encoding="utf-8")
    assert 'src="financiamento-regras.js"' in html and 'src="financiamento.js"' in html
