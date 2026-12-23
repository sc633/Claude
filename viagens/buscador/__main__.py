"""Gera o site de viagens a partir do viagens.yaml.

Uso: python -m buscador --config viagens.yaml --saida _site
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from .config import ErroConfig, carregar

log = logging.getLogger("viagens")
FUSO = ZoneInfo("America/Sao_Paulo")
PASTA_SITE = Path(__file__).resolve().parent.parent / "site"


def gerar(config: Path, saida: Path) -> dict:
    dados = {"gerado_em": datetime.now(FUSO).isoformat(timespec="minutes"), **carregar(config)}
    shutil.copytree(PASTA_SITE, saida, dirs_exist_ok=True)
    (saida / "viagens.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    return dados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("viagens.yaml"))
    parser.add_argument("--saida", type=Path, default=Path("_site"))
    args = parser.parse_args(argv)
    try:
        dados = gerar(args.config, args.saida)
    except (ErroConfig, OSError, yaml.YAMLError) as erro:
        log.error("Site não gerado: %s", erro)
        return 1
    log.info("%d rota(s) em %s", len(dados["rotas"]), args.saida)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    sys.exit(main())
