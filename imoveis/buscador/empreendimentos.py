"""Loteamentos e imóveis na planta: lista mantida à mão em empreendimentos.yaml, com a fonte de cada dado."""
from __future__ import annotations

from pathlib import Path

import yaml

ARQUIVO = Path(__file__).resolve().parent.parent / "empreendimentos.yaml"


def carregar(arquivo: Path = ARQUIVO) -> dict:
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8")) or {}
    return {"conferidos_em": dados["conferidos_em"], "loteamentos": dados["loteamentos"], "na_planta": dados["na_planta"]}
