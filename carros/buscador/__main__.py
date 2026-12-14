"""Executa a busca e gera o site.

Uso: python -m buscador --config config.yaml --saida _site [--anterior URL] [--debug dir]
"""
from __future__ import annotations

import argparse
from dataclasses import fields
import json
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import filtros, historico
from .config import Config, carregar
from .fontes import FONTES
from .http import Cliente
from .modelos import Anuncio

log = logging.getLogger("buscador")
FUSO = ZoneInfo("America/Sao_Paulo")
PASTA_SITE = Path(__file__).resolve().parent.parent / "site"


def _gravador_debug(pasta: Path | None):
    def gravar(nome: str, conteudo: str) -> None:
        if pasta:
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / nome).write_text(conteudo, encoding="utf-8")

    return gravar


def coletar_tudo(cfg: Config, cliente, debug) -> tuple[list[Anuncio], list[dict]]:
    anuncios: list[Anuncio] = []
    status: list[dict] = []
    for nome, coletar in FONTES.items():
        opcoes = cfg.fontes.get(nome) or {}
        if not opcoes.get("ativo", False):
            continue
        try:
            achados = coletar(cliente, opcoes, debug)
            anuncios.extend(achados)
            status.append({"fonte": nome, "ok": True, "coletados": len(achados)})
            log.info("%s: %d anúncios coletados", nome, len(achados))
        except Exception as erro:  # uma fonte quebrada não derruba as outras
            log.exception("Fonte %s falhou", nome)
            status.append({"fonte": nome, "ok": False, "erro": str(erro)[:300]})
    return anuncios, status


def herdar_de_fontes_com_falha(status: list[dict], anterior: dict) -> list[Anuncio]:
    """Anúncios da execução anterior das fontes que falharam agora."""
    falharam = {s["fonte"] for s in status if not s["ok"]}
    campos = {f.name for f in fields(Anuncio)}
    return [
        Anuncio(**{k: v for k, v in a.items() if k in campos})
        for a in anterior.get("anuncios") or []
        if a.get("fonte") in falharam
    ]


def montar_dados(cfg: Config, anuncios: list[Anuncio], status: list[dict], agora: datetime) -> dict:
    por_fonte = {}
    for a in anuncios:
        por_fonte[a.fonte] = por_fonte.get(a.fonte, 0) + 1
    return {
        "gerado_em": agora.isoformat(timespec="minutes"),
        "busca": {"preco_max": cfg.preco_max, "cidades": list(cfg.cidades)},
        "financiamento": cfg.financiamento,
        "favoritos": [f.nome for f in cfg.favoritos],
        "fontes": [{**s, "no_filtro": por_fonte.get(s["fonte"], 0)} for s in status],
        "anuncios": [a.para_dict() for a in anuncios],
    }


def executar(cfg: Config, saida: Path, anterior_origem: str | None, cliente, debug, agora: datetime) -> dict:
    anterior = historico.carregar_anterior(anterior_origem)
    brutos, status = coletar_tudo(cfg, cliente, debug)
    if not brutos and anterior.get("anuncios"):
        log.error("Nenhuma fonte trouxe anúncios; mantendo a lista anterior")
        dados = {**anterior, "fontes": [{**s, "no_filtro": 0} for s in status]}
    else:
        filtrados = filtros.aplicar(brutos + herdar_de_fontes_com_falha(status, anterior), cfg)
        mesclados = historico.mesclar(filtrados, anterior, agora.date().isoformat())
        dados = montar_dados(cfg, filtros.ordenar(mesclados, cfg), status, agora)
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "anuncios.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    for arquivo in PASTA_SITE.iterdir():
        shutil.copy2(arquivo, saida / arquivo.name)
    return dados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--saida", default="_site")
    parser.add_argument("--anterior", help="URL ou caminho do anuncios.json anterior")
    parser.add_argument("--debug", help="pasta para salvar páginas brutas")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    cfg = carregar(args.config)
    debug = _gravador_debug(Path(args.debug) if args.debug else None)
    dados = executar(cfg, Path(args.saida), args.anterior, Cliente(), debug, datetime.now(FUSO))
    log.info("%d anúncios no site", len(dados.get("anuncios") or []))
    return 0 if any(s["ok"] for s in dados["fontes"]) else 1


if __name__ == "__main__":
    sys.exit(main())
