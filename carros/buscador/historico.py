"""Compara com a execução anterior: anúncios novos e mudanças de preço."""
from __future__ import annotations

import json
import logging
import time
from dataclasses import fields
from datetime import date, timedelta
from pathlib import Path

import requests

from .modelos import Anuncio

log = logging.getLogger(__name__)
DIAS_TOLERANCIA = 7  # anúncio some do site após 7 dias sem ser visto (pedido do dono, 23/12/2026)
TENTATIVAS = 3
PAUSA_S = 10.0


class HistoricoIndisponivel(RuntimeError):
    """O site publicado não respondeu: melhor não publicar do que apagar o histórico."""


def _baixar(url: str) -> object:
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
    """Lê o anuncios.json anterior (caminho ou URL). Vazio só se ainda não existe."""
    if not origem:
        return {}
    if origem.startswith("http"):
        dados = _baixar(origem)
    else:
        caminho = Path(origem)
        try:
            dados = json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}
        except ValueError as erro:
            log.warning("Histórico ilegível em %s: %s", origem, erro)
            dados = {}
    return dados if isinstance(dados, dict) else {}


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


def _anuncio_de(item, campos: set[str]) -> Anuncio | None:
    if not isinstance(item, dict):
        return None
    try:
        anuncio = Anuncio(**{k: v for k, v in item.items() if k in campos})
    except TypeError:  # item antigo ou incompleto
        return None
    return anuncio if isinstance(anuncio.preco, int) else None


def recentes_nao_vistos(atuais: list[Anuncio], anterior: dict, hoje: str,
                        vistos_agora: set[str] | None = None) -> list[Anuncio]:
    """Anúncios da execução anterior que não vieram agora (bloqueio, falha), vistos há pouco.

    vistos_agora: chaves que vieram nesta execução mas saíram no filtro (preço subiu etc.);
    esses não voltam com o dado velho.
    """
    limite = (date.fromisoformat(hoje) - timedelta(days=DIAS_TOLERANCIA)).isoformat()
    fora = {a.chave for a in atuais} | (vistos_agora or set())
    campos = {f.name for f in fields(Anuncio)}
    itens = anterior.get("anuncios") if isinstance(anterior.get("anuncios"), list) else []
    mantidos = []
    for item in itens:
        if not isinstance(item, dict) or item.get("chave") in fora:
            continue
        if str(item.get("ultimo_visto") or item.get("primeiro_visto") or "") < limite:
            continue
        anuncio = _anuncio_de(item, campos)
        if anuncio:
            mantidos.append(anuncio)
    return mantidos
