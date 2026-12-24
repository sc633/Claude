"""Gera o site de viagens a partir do viagens.yaml.

Uso: python -m buscador --config viagens.yaml --saida _site [--sem-rede]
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

from . import buser, voos
from .config import ErroConfig, carregar
from .http import Cliente

log = logging.getLogger("viagens")
PAUSA_S = 2.0
FUSO = ZoneInfo("America/Sao_Paulo")
PASTA_SITE = Path(__file__).resolve().parent.parent / "site"


def gerar(config: Path, saida: Path, cliente=None) -> dict:
    """Sem cliente, usa só os preços do arquivo."""
    agora = datetime.now(FUSO)
    rotas = carregar(config)
    if cliente:
        rotas = voos.atualizar(buser.atualizar(rotas, cliente, agora.date()), cliente, agora.date())
    dados = {"gerado_em": agora.isoformat(timespec="minutes"), **rotas}
    shutil.copytree(PASTA_SITE, saida, dirs_exist_ok=True)
    (saida / "viagens.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    return dados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("viagens.yaml"))
    parser.add_argument("--saida", type=Path, default=Path("_site"))
    parser.add_argument("--sem-rede", action="store_true", help="não lê preços na internet")
    args = parser.parse_args(argv)
    try:
        dados = gerar(args.config, args.saida, None if args.sem_rede else Cliente(pausa_s=PAUSA_S))
    except (ErroConfig, OSError, yaml.YAMLError) as erro:
        log.error("Site não gerado: %s", erro)
        return 1
    log.info("%d rota(s) em %s", len(dados["rotas"]), args.saida)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    sys.exit(main())
