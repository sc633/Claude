"""Histórico: download do anuncios.json anterior."""
import json

import pytest
import requests

from buscador import historico

class Resp:
    def __init__(self, status, corpo=None):
        self.status_code, self._corpo = status, corpo

    def json(self):
        return self._corpo


def test_historico_404_e_primeira_execucao(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(404))
    assert historico.carregar_anterior("https://x/anuncios.json") == {}


def test_historico_fora_do_ar_aborta_em_vez_de_apagar(monkeypatch):
    chamadas = []

    def get(*a, **k):
        chamadas.append(1)
        raise requests.ConnectionError("caiu")

    monkeypatch.setattr(historico.requests, "get", get)
    monkeypatch.setattr(historico, "PAUSA_S", 0)
    with pytest.raises(historico.HistoricoIndisponivel):
        historico.carregar_anterior("https://x/anuncios.json")
    assert len(chamadas) == historico.TENTATIVAS


def test_historico_503_aborta(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(503))
    monkeypatch.setattr(historico, "PAUSA_S", 0)
    with pytest.raises(historico.HistoricoIndisponivel):
        historico.carregar_anterior("https://x/anuncios.json")


def test_historico_que_nao_e_dict_vira_vazio(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(200, [1, 2]))
    assert historico.carregar_anterior("https://x/anuncios.json") == {}



def test_historico_local_ilegivel_ou_ausente_vira_vazio(tmp_path):
    ruim = tmp_path / "ruim.json"
    ruim.write_text("{nao e json")
    assert historico.carregar_anterior(str(ruim)) == {}
    assert historico.carregar_anterior(str(tmp_path / "nao-existe.json")) == {}
    assert historico.carregar_anterior(None) == {}


def test_recentes_ignora_item_quebrado():
    anterior = {"anuncios": [{"chave": "olx:7", "ultimo_visto": "2026-12-15", "preco": "caro"},
                             {"chave": "olx:8", "ultimo_visto": "2026-12-15", "sem": "campos"}, "lixo"]}
    assert historico.recentes_nao_vistos([], anterior, "2026-12-16") == []
