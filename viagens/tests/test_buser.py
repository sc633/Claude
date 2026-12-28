import copy
from datetime import date
from pathlib import Path

import pytest

from buscador import buser
from buscador.http import Cliente, ErroHttp

HOJE = date(2026, 12, 23)
PAGINA = (Path(__file__).parent / "fixtures" / "buser.html").read_text(encoding="utf-8")
OPCAO = {"categoria": "onibus", "nome": "Buser", "leitor": "buser", "preco": 120, "duracao_min": 345,
         "link": "https://www.buser.com.br/onibus/belo-horizonte-mg/diamantina-mg",
         "fonte": "Buson", "visto_em": "2026-01-01", "confirmado": False}
VOLTA = "https://www.buser.com.br/onibus/diamantina-mg/belo-horizonte-mg"
DADOS = {"rotas": [{"id": "diamantina", "opcoes": [OPCAO, {**OPCAO, "leitor": ""}]}]}


class ClienteFalso:
    def __init__(self, resposta):
        self.resposta = resposta
        self.urls = []

    def get(self, url, **_):
        self.urls.append(url)
        if isinstance(self.resposta, Exception):
            raise self.resposta
        return self.resposta


def test_le_saidas_sem_repetir_a_recomendada():
    saidas = buser.ler(PAGINA, HOJE)
    assert [s["preco"] for s in saidas] == [48.9, 77.9, 89.9]
    assert saidas[0] == {"preco": 48.9, "data": "2027-01-02", "hora": "18:00", "duracao_min": 315,
                         "embarque": "PUC Minas Lourdes", "poltrona": "Semi-leito"}


@pytest.mark.parametrize("texto, minutos", [("5h15min", 315), ("9h", 540), ("45min", 45), ("", None)])
def test_duracao(texto, minutos):
    assert buser.minutos(texto) == minutos


def test_data_do_ano_seguinte_quando_ja_passou():
    assert buser.data_iso("02/01", HOJE) == "2027-01-02"
    assert buser.data_iso("23/12", HOJE) == "2026-12-23"
    assert buser.data_iso("31/02", HOJE) is None


def test_atualiza_preco_e_marca_como_confirmado_sem_alterar_a_entrada():
    original = copy.deepcopy(DADOS)
    cliente = ClienteFalso(PAGINA)
    novo = buser.atualizar(DADOS, cliente, HOJE)
    lida, intocada = novo["rotas"][0]["opcoes"]
    melhor = lida["viagens"][0]
    assert lida["preco"] == melhor["preco"] == round(melhor["ida"]["preco"] + melhor["volta"]["preco"], 2)
    assert (lida["duracao_min"], lida["confirmado"]) == (melhor["ida"]["duracao_min"], True)
    assert (lida["fonte"], lida["visto_em"]) == ("Buser", "2026-12-23")
    assert lida["link_volta"] == VOLTA
    assert intocada == DADOS["rotas"][0]["opcoes"][1]
    assert cliente.urls == [OPCAO["link"], VOLTA]
    assert DADOS == original


@pytest.mark.parametrize("resposta", [ErroHttp("HTTP 403"), "<html>0 horários</html>"])
def test_falha_ou_pagina_sem_viagem_mantem_o_preco_do_arquivo(resposta):
    assert buser.atualizar(DADOS, ClienteFalso(resposta), HOJE) == DADOS


def test_recusa_do_site_encerra_na_primeira_tentativa_com_o_cliente_real():
    class Sessao:
        chamadas = 0

        def get(self, url, headers, timeout):
            assert all(isinstance(v, str) for v in headers.values())
            self.chamadas += 1
            return type("Resposta", (), {"status_code": 403, "text": "Forbidden"})()

    sessao = Sessao()
    assert buser.atualizar(DADOS, Cliente(sessao, pausa_s=0), HOJE) == DADOS
    assert sessao.chamadas == 1


def saida(preco, data, hora="08:00", duracao=300):
    return {"preco": preco, "data": data, "hora": hora, "duracao_min": duracao}


def test_volta_mais_barata_so_vale_depois_da_chegada_e_ate_quinze_dias():
    voltas = [saida(10, "2027-01-01"), saida(20, "2027-01-02", "20:00"), saida(60, "2027-01-04"),
              saida(50, "2027-01-05"), saida(15, "2027-02-20")]
    [par] = buser.viagens([saida(40, "2027-01-02")], voltas)
    assert (par["preco"], par["volta"]["data"]) == (90, "2027-01-05")


def test_fim_de_semana_depois_de_duas_semanas():
    assert buser.fim_de_semana(HOJE) == (date(2027, 1, 8), date(2027, 1, 10))
    assert buser.fim_de_semana(date(2026, 12, 25)) == (date(2027, 1, 8), date(2027, 1, 10))


def test_sem_datas_que_combinem_consulta_um_fim_de_semana(monkeypatch):
    monkeypatch.setattr(buser, "ler", lambda pagina, hoje: pagina)
    paginas = {OPCAO["link"]: [], VOLTA: [saida(95.9, "2026-12-28")],
               f"{OPCAO['link']}?ida=2027-01-08": [saida(80, "2027-01-08")],
               f"{VOLTA}?ida=2027-01-10": [saida(95.9, "2027-01-10")]}
    cliente = type("C", (), {"get": lambda self, url, **_: paginas[url]})()
    lida = buser.atualizar(DADOS, cliente, HOJE)["rotas"][0]["opcoes"][0]
    assert (lida["preco"], lida["confirmado"]) == (175.9, True)
    assert (lida["link"], lida["link_volta"]) == (f"{OPCAO['link']}?ida=2027-01-08", f"{VOLTA}?ida=2027-01-10")


def test_estrada_curta_permite_voltar_no_mesmo_dia():
    [par] = buser.viagens([saida(40, "2027-01-02", duracao=75)], [saida(40, "2027-01-02", "17:00", 75)])
    assert par["preco"] == 80


def test_viagens_da_mais_barata_para_a_mais_cara_e_vazio_sem_par():
    idas, voltas = [saida(90, "2027-01-02"), saida(40, "2027-01-03")], [saida(50, "2027-01-06")]
    assert [p["preco"] for p in buser.viagens(idas, voltas)] == [90, 140]
    assert buser.viagens(idas, [saida(50, "2026-12-30")]) == []
