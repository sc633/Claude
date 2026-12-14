"""Compara com a execução anterior: anúncios novos e mudanças de preço."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import requests

from .modelos import Anuncio

log = logging.getLogger(__name__)


def carregar_anterior(origem: str | None) -> dict:
    """Lê o anuncios.json anterior de um caminho local ou URL. Vazio se não houver."""
    if not origem:
        return {}
    try:
        if origem.startswith("http"):
            resp = requests.get(origem, timeout=30)
            if resp.status_code != 200:
                log.info("Sem histórico em %s (HTTP %s)", origem, resp.status_code)
                return {}
            return resp.json()
        caminho = Path(origem)
        return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}
    except (requests.RequestException, ValueError) as erro:
        log.warning("Histórico ignorado (%s): %s", origem, erro)
        return {}


def mesclar(anuncios: list[Anuncio], anterior: dict, hoje: str) -> list[Anuncio]:
    vistos = {a["chave"]: a for a in anterior.get("anuncios") or [] if "chave" in a}
    resultado = []
    for anuncio in anuncios:
        antes = vistos.get(anuncio.chave)
        if not antes:
            resultado.append(anuncio.com(primeiro_visto=hoje))
            continue
        preco_antes = antes.get("preco")
        preco_anterior = preco_antes if preco_antes != anuncio.preco else antes.get("preco_anterior")
        resultado.append(
            anuncio.com(
                primeiro_visto=antes.get("primeiro_visto") or hoje,
                preco_anterior=preco_anterior,
            )
        )
    return resultado
