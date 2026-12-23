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
    assert (lida["preco"], lida["duracao_min"], lida["confirmado"]) == (48.9, 315, True)
    assert (lida["fonte"], lida["visto_em"]) == ("Buser", "2026-12-23")
    assert len(lida["saidas"]) == 3
    assert intocada == DADOS["rotas"][0]["opcoes"][1]
    assert cliente.urls == [OPCAO["link"]]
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
