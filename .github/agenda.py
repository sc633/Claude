"""Decide se a rodada agendada deve acontecer e de quem é a vez de ler a OLX.

O GitHub atrasa (até ~5 h) e às vezes pula horários. Por isso há várias tentativas perto da meia-noite e
do meio-dia: a primeira que chega roda, e as outras saem sem fazer nada.

A OLX recusa o robô quando recebe visitas demais. Cada site a lê uma vez por dia: imóveis na rodada da
noite, carros na do dia. Rodada de publicação (push) não visita a OLX.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone

BRASILIA = timezone(timedelta(hours=-3))
JANELA = timedelta(hours=5)


def olx_de_quem(evento: str, agora: datetime) -> str:
    """'imoveis' (20h às 8h), 'carros' (8h às 20h) ou 'ninguem'. `workflow_dispatch` conta como agendada."""
    if evento not in ("schedule", "workflow_dispatch"):
        return "ninguem"
    return "carros" if 8 <= agora.astimezone(BRASILIA).hour < 20 else "imoveis"


def deve_rodar(evento: str, agora: datetime, rodadas: list[dict]) -> bool:
    """rodadas: [{'inicio': ISO, 'evento': str, 'buscou': bool}], sem a atual."""
    if evento != "schedule":
        return True
    return not any(r["buscou"] and r["evento"] != "push"
                   and agora - datetime.fromisoformat(r["inicio"].replace("Z", "+00:00")) < JANELA for r in rodadas)


def _gh(caminho: str) -> dict:
    saida = subprocess.run(["gh", "api", caminho], capture_output=True, text=True, check=True, timeout=60).stdout
    return json.loads(saida)


def rodadas_recentes(repo: str, atual: str, branch: str, agora: datetime) -> list[dict]:
    lista = _gh(f"repos/{repo}/actions/workflows/carros.yml/runs?branch={branch}&per_page=15")["workflow_runs"]
    recentes = []
    for r in lista:
        velha = agora - datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) >= JANELA
        if str(r["id"]) == atual or velha or r["event"] == "push":
            continue
        # Tentativa pulada também termina como "success": só vale se o passo de busca rodou bem.
        jobs = _gh(f"repos/{repo}/actions/runs/{r['id']}/jobs")["jobs"]
        buscou = any(j["name"] == "buscar" and j["conclusion"] == "success" for j in jobs)
        recentes.append({"inicio": r["created_at"], "evento": r["event"], "buscou": buscou})
    return recentes


def main() -> None:
    evento, agora = os.environ["GITHUB_EVENT_NAME"], datetime.now(timezone.utc)
    rodadas: list[dict] = []
    if evento == "schedule":
        try:
            rodadas = rodadas_recentes(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"],
                                       os.environ["GITHUB_REF_NAME"], agora)
        except (subprocess.SubprocessError, OSError, KeyError, ValueError) as erro:
            print(f"Não deu para ver as rodadas anteriores ({erro}); roda mesmo assim")
    rodar, olx = "sim" if deve_rodar(evento, agora, rodadas) else "nao", olx_de_quem(evento, agora)
    print(f"evento={evento} rodar={rodar} olx={olx} recentes={rodadas}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as saida:
        saida.write(f"rodar={rodar}\nolx={olx}\n")


if __name__ == "__main__":
    main()
