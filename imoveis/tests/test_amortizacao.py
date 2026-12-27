"""Contas da calculadora de amortização (site/amortizacao-regras.js), rodadas no Node."""
import json
import math
import shutil
import subprocess

import pytest

from conftest import RAIZ

REGRAS = RAIZ / "site" / "amortizacao-regras.js"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
# R$ 100 mil em 100 meses a 1% ao mês (12% ao ano): contas redondas.
BASE = {"saldo": 100000, "anual": 12, "prazo": 100, "sistema": "sac", "extra": 0, "cada": 1, "modo": "prazo"}


def _js(expressao, **pedido):
    codigo = (f"const A = require({json.dumps(str(REGRAS))}); const p = {json.dumps({**BASE, **pedido})};"
              f"const r = A.simular(p); console.log(JSON.stringify({expressao}))")
    feito = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True)
    return json.loads(feito.stdout)


def _price(saldo, meses, i=.01):
    return saldo * i / (1 - (1 + i) ** -meses)


def test_sac_sem_extra_confere_com_a_conta_a_mao():
    r = _js("{...r, linhas: r.linhas.slice(0, 2)}")
    assert r["meses"] == 100 and r["juros"] == pytest.approx(1000 * 101 / 2)
    primeira, segunda = r["linhas"]
    assert (primeira["juros"], primeira["amortizacao"], primeira["parcela"]) == (1000, 1000, 2000)
    assert segunda["parcela"] == pytest.approx(1990) and segunda["saldo"] == pytest.approx(98000)


def test_price_sem_extra_tem_parcela_fixa():
    r = _js("({m: r.meses, j: r.juros, p: r.linhas.map((l) => l.parcela)})", sistema="price")
    assert r["m"] == 100 and r["j"] == pytest.approx(_price(100000, 100) * 100 - 100000)
    assert min(r["p"]) == pytest.approx(max(r["p"])) == pytest.approx(_price(100000, 100))


def test_sac_extra_todo_mes_reduzindo_o_prazo():
    # Amortiza 1.000 + 1.000 por mês: acaba em 50 meses, com juros de 1% sobre 100, 98, ..., 2 mil.
    r = _js("({m: r.meses, j: r.juros, e: r.extras})", extra=1000)
    assert r["m"] == 50 and r["j"] == pytest.approx(.01 * 2000 * 50 * 51 / 2) and r["e"] == pytest.approx(50000)


def test_extra_uma_vez_hoje_reduzindo_a_parcela():
    sac = _js("({m: r.meses, p: r.linhas[0].parcela})", extra=20000, cada=0, modo="parcela")
    assert sac["m"] == 100 and sac["p"] == pytest.approx(80000 / 100 + 800)
    price = _js("({m: r.meses, p: r.linhas[0].parcela})", extra=20000, cada=0, modo="parcela", sistema="price")
    assert price["m"] == 100 and price["p"] == pytest.approx(_price(80000, 100))


def test_price_extra_uma_vez_reduzindo_o_prazo_mantem_a_parcela():
    r = _js("({m: r.meses, p: r.linhas[0].parcela, u: r.ultima})", extra=20000, cada=0, sistema="price")
    parcela = _price(100000, 100)
    assert r["p"] == pytest.approx(parcela) and r["u"] <= parcela
    assert r["m"] == math.ceil(-math.log(1 - 80000 * .01 / parcela) / math.log(1.01))


def test_extra_a_cada_ano_cai_nos_meses_certos():
    assert _js("r.linhas.filter((l) => l.extra).map((l) => l.mes).slice(0, 3)", extra=5000, cada=12) == [12, 24, 36]
    assert _js("r.linhas.filter((l) => l.extra).map((l) => l.mes).slice(0, 2)", extra=5000, cada=24) == [24, 48]


@pytest.mark.parametrize("sistema", ["sac", "price"])
@pytest.mark.parametrize("cada", [0, 1, 12, 24])
@pytest.mark.parametrize("modo", ["prazo", "parcela"])
def test_a_divida_fecha_em_zero_e_tudo_que_foi_pago_bate(sistema, cada, modo):
    r = _js("({s: r.linhas.at(-1).saldo, j: r.juros, e: r.extras, t: r.total, a: r.linhas.reduce((x, l) => x + l.amortizacao, 0)})",
            sistema=sistema, cada=cada, modo=modo, extra=3000)
    assert r["s"] == pytest.approx(0, abs=.01)
    assert r["a"] + r["e"] == pytest.approx(100000) and r["t"] == pytest.approx(100000 + r["j"])


@pytest.mark.parametrize("sistema", ["sac", "price"])
def test_reduzir_o_prazo_economiza_mais_juros_que_reduzir_a_parcela(sistema):
    normal, prazo, parcela = (_js("r.juros", sistema=sistema, **k) for k in (
        {}, {"extra": 10000, "cada": 0}, {"extra": 10000, "cada": 0, "modo": "parcela"}))
    assert prazo < parcela < normal


def test_extra_maior_que_a_divida_quita_e_taxa_zero_funciona():
    assert _js("[r.meses, r.juros, r.extras, r.linhas.length]", extra=500000, cada=0) == [0, 0, 100000, 0]
    assert _js("[r.meses, r.juros]", anual=0, sistema="price") == [100, 0]


def test_sem_divida_ou_sem_prazo_nao_ha_conta():
    assert _js("r", saldo=0) is None and _js("r", prazo=0) is None


def test_resumo_por_ano_soma_os_meses():
    anos = _js("A.porAno(r.linhas)")
    assert len(anos) == 9 and [a["ano"] for a in anos][:2] == [1, 2]
    assert sum(a["juros"] for a in anos) == pytest.approx(50500) and anos[-1]["saldo"] == pytest.approx(0, abs=.01)


def test_pagina_carrega_a_calculadora():
    html = (RAIZ / "site" / "index.html").read_text(encoding="utf-8")
    assert 'src="amortizacao-regras.js"' in html and 'src="amortizacao.js"' in html and 'id="amortizacao"' in html
