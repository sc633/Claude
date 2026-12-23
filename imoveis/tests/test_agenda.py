"""Agenda das rodadas (.github/agenda.py): trava contra repetição e vez de cada site na OLX."""
import importlib.util
from datetime import datetime, timedelta, timezone

import pytest

from conftest import RAIZ

_spec = importlib.util.spec_from_file_location("agenda", RAIZ.parent / ".github" / "agenda.py")
agenda = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(agenda)
BR = timezone(timedelta(hours=-3))


def _as(hora, dia=23):
    return datetime(2026, 12, dia, hora, 43, tzinfo=BR)


def _rodada(inicio, evento="schedule", buscou=True):
    return {"inicio": inicio.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "evento": evento, "buscou": buscou}


@pytest.mark.parametrize("hora, vez", [(23, "imoveis"), (0, "imoveis"), (5, "imoveis"), (7, "imoveis"),
                                       (8, "carros"), (12, "carros"), (19, "carros"), (20, "imoveis")])
def test_olx_uma_vez_por_dia_para_cada_site(hora, vez):
    assert agenda.olx_de_quem("schedule", _as(hora)) == vez


def test_publicacao_nao_visita_a_olx_e_sempre_roda():
    assert agenda.olx_de_quem("push", _as(12)) == "ninguem"
    assert agenda.deve_rodar("push", _as(12), [_rodada(_as(11))])
    assert agenda.deve_rodar("workflow_dispatch", _as(12), [_rodada(_as(11))])


def test_segunda_tentativa_da_mesma_janela_nao_repete():
    assert not agenda.deve_rodar("schedule", _as(1), [_rodada(_as(0))])
    assert agenda.deve_rodar("schedule", _as(12), [_rodada(_as(2))])


def test_tentativa_que_falhou_foi_pulada_ou_era_publicacao_nao_trava():
    assert agenda.deve_rodar("schedule", _as(1), [_rodada(_as(0), buscou=False), _rodada(_as(0), evento="push")])


def test_rodadas_puladas_e_antigas_nao_contam(monkeypatch):
    agora = _as(2).astimezone(timezone.utc)
    iso = lambda h: (agora - timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    respostas = {"runs?": {"workflow_runs": [
        {"id": 1, "created_at": iso(0), "event": "schedule"}, {"id": 2, "created_at": iso(1), "event": "schedule"},
        {"id": 3, "created_at": iso(2), "event": "schedule"}, {"id": 4, "created_at": iso(9), "event": "schedule"}]},
        "/2/": {"jobs": [{"name": "agenda", "conclusion": "success"}, {"name": "buscar", "conclusion": "skipped"}]},
        "/3/": {"jobs": [{"name": "buscar", "conclusion": "success"}]}}
    monkeypatch.setattr(agenda, "_gh", lambda c: next(v for k, v in respostas.items() if k in c))
    assert [r["buscou"] for r in agenda.rodadas_recentes("a/b", "1", "x", agora)] == [False, True]
