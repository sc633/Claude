"""Histórico de preços: lê o desejos.json publicado antes e acrescenta o menor preço de hoje."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import requests

log = logging.getLogger(__name__)
TENTATIVAS = 3
PAUSA_S = 10.0
DIAS_GUARDADOS = 180


class HistoricoIndisponivel(RuntimeError):
    """O site publicado não respondeu: melhor não publicar do que apagar o histórico."""


def _baixar(url: str) -> dict:
    ultimo = ""
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resp = requests.get(url, timeout=30)
            if resp.status_code == 404:
                log.info("Sem histórico em %s (primeira execução)", url)
                return {}
            if resp.status_code == 200:
                return resp.json()
            ultimo = f"HTTP {resp.status_code}"
        except ValueError as erro:  # JSON corrompido não melhora repetindo
            log.warning("Histórico ilegível em %s: %s", url, erro)
            return {}
        except requests.RequestException as erro:
            ultimo = str(erro)
        log.warning("Histórico em %s falhou (%s), tentativa %d", url, ultimo, tentativa)
        time.sleep(PAUSA_S * tentativa)
    raise HistoricoIndisponivel(f"{url}: {ultimo}")


def carregar_anterior(origem: str | None) -> dict:
    if not origem:
        return {}
    if origem.startswith(("http://", "https://")):
        dados = _baixar(origem)
    else:
        caminho = Path(origem)
        if not caminho.exists():
            return {}
        try:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
        except ValueError:
            log.warning("Histórico ilegível em %s", origem)
            return {}
    return dados if isinstance(dados, dict) else {}


def por_id(anterior: dict) -> dict[str, dict]:
    return {d["id"]: d for d in anterior.get("desejos") or [] if isinstance(d, dict) and d.get("id")}


def atualizar(historico: list[dict], hoje: str, preco: float | None) -> list[dict]:
    """Novo histórico com o menor preço do dia. Sem preço hoje, fica como estava."""
    pontos = [p for p in historico or [] if isinstance(p, dict) and p.get("data") and p.get("preco") is not None]
    if preco is None:
        return pontos[-DIAS_GUARDADOS:]
    if pontos and pontos[-1]["data"] == hoje:
        ultimo = pontos[-1]
        pontos = pontos[:-1] + [{"data": hoje, "preco": min(ultimo["preco"], preco)}]
    else:
        pontos = pontos + [{"data": hoje, "preco": preco}]
    return pontos[-DIAS_GUARDADOS:]


def variacao(historico: list[dict]) -> float | None:
    """Diferença entre o preço de hoje e o do dia anterior registrado (negativo = caiu)."""
    if len(historico) < 2:
        return None
    return round(historico[-1]["preco"] - historico[-2]["preco"], 2)


def menor_de_todos(historico: list[dict]) -> float | None:
    return min((p["preco"] for p in historico), default=None)
