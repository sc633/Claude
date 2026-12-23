import json

import pytest

from buscador import historico
from buscador.config import ConfigInvalida, de_dict


def test_novo_dia_acrescenta_ponto():
    h = historico.atualizar([{"data": "2026-12-20", "preco": 30.0}], "2026-12-21", 25.0)
    assert h == [{"data": "2026-12-20", "preco": 30.0}, {"data": "2026-12-21", "preco": 25.0}]
    assert historico.variacao(h) == -5.0
    assert historico.menor_de_todos(h) == 25.0


def test_mesmo_dia_guarda_o_menor():
    h = historico.atualizar([{"data": "2026-12-21", "preco": 20.0}], "2026-12-21", 22.0)
    assert h == [{"data": "2026-12-21", "preco": 20.0}]


def test_sem_preco_hoje_mantem_historico():
    antes = [{"data": "2026-12-20", "preco": 30.0}]
    assert historico.atualizar(antes, "2026-12-21", None) == antes


def test_historico_tem_limite_de_dias():
    antes = [{"data": f"d{i}", "preco": 1.0} for i in range(historico.DIAS_GUARDADOS)]
    assert len(historico.atualizar(antes, "hoje", 2.0)) == historico.DIAS_GUARDADOS


def test_anterior_de_arquivo_inexistente_ou_ilegivel(tmp_path):
    assert historico.carregar_anterior(str(tmp_path / "nada.json")) == {}
    ruim = tmp_path / "ruim.json"
    ruim.write_text("{", encoding="utf-8")
    assert historico.carregar_anterior(str(ruim)) == {}


def test_por_id(tmp_path):
    arq = tmp_path / "d.json"
    arq.write_text(json.dumps({"desejos": [{"id": "a", "x": 1}, {"sem": "id"}]}), encoding="utf-8")
    assert historico.por_id(historico.carregar_anterior(str(arq))) == {"a": {"id": "a", "x": 1}}


def test_config_valida_prioridade_e_ids():
    with pytest.raises(ConfigInvalida):
        de_dict({"desejos": [{"nome": "X", "prioridade": "urgente"}]})
    with pytest.raises(ConfigInvalida):
        de_dict({"desejos": [{"nome": "Fone"}, {"nome": "fone"}]})
    with pytest.raises(ConfigInvalida):
        de_dict({"desejos": [{"nome": "X", "preco_alvo": "barato"}]})


def test_config_descarta_link_que_nao_e_https():
    d = de_dict({"desejos": [{"nome": "X", "link": "javascript:alert(1)"}]}).desejos[0]
    assert d.link == "" and d.busca == "X" and d.prioridade == 2


class Resp:
    def __init__(self, status, corpo=None):
        self.status_code, self._corpo = status, corpo

    def json(self):
        if isinstance(self._corpo, Exception):
            raise self._corpo
        return self._corpo


def test_site_ainda_sem_desejos_e_primeira_execucao(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(404))
    assert historico.carregar_anterior("https://x/desejos.json") == {}


def test_site_fora_do_ar_aborta_em_vez_de_apagar_historico(monkeypatch):
    import requests

    def get(*a, **k):
        raise requests.ConnectionError("caiu")

    monkeypatch.setattr(historico.requests, "get", get)
    monkeypatch.setattr(historico, "PAUSA_S", 0)
    with pytest.raises(historico.HistoricoIndisponivel):
        historico.carregar_anterior("https://x/desejos.json")


def test_json_publicado_corrompido_ou_lista_vira_vazio(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(200, ValueError("ruim")))
    assert historico.carregar_anterior("https://x/desejos.json") == {}
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(200, [1]))
    assert historico.carregar_anterior("https://x/desejos.json") == {}


def test_config_le_grupo_de_opcoes():
    cfg = de_dict({"desejos": [{"nome": "Garmin 55", "grupo": " Relógio "}, {"nome": "Garmin 165", "grupo": "Relógio"}]})
    assert [d.grupo for d in cfg.desejos] == ["Relógio", "Relógio"]
    assert de_dict({"desejos": [{"nome": "X"}]}).desejos[0].grupo == ""
