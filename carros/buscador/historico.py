"""Compara com a execução anterior: anúncios novos e mudanças de preço."""
from __future__ import annotations

import json
import logging
from dataclasses import fields
from datetime import date, timedelta
from pathlib import Path

import requests

from .modelos import Anuncio

log = logging.getLogger(__name__)
DIAS_TOLERANCIA = 3  # anúncio some do site após 3 dias sem ser visto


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
            resultado.append(anuncio.com(primeiro_visto=hoje, ultimo_visto=hoje))
            continue
        preco_antes = antes.get("preco")
        preco_anterior = preco_antes if preco_antes != anuncio.preco else antes.get("preco_anterior")
        resultado.append(
            anuncio.com(
                primeiro_visto=antes.get("primeiro_visto") or hoje,
                ultimo_visto=hoje,
                preco_anterior=preco_anterior,
            )
        )
    return resultado


def recentes_nao_vistos(atuais: list[Anuncio], anterior: dict, hoje: str) -> list[Anuncio]:
    """Anúncios da execução anterior que não vieram agora (bloqueio, falha), vistos há pouco."""
    limite = (date.fromisoformat(hoje) - timedelta(days=DIAS_TOLERANCIA)).isoformat()
    presentes = {a.chave for a in atuais}
    campos = {f.name for f in fields(Anuncio)}
    return [
        Anuncio(**{k: v for k, v in a.items() if k in campos})
        for a in anterior.get("anuncios") or []
        if a.get("chave") not in presentes
        and (a.get("ultimo_visto") or a.get("primeiro_visto") or "") >= limite
    ]
