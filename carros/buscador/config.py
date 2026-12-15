"""Leitura e validação da configuração."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .texto import normalizar


@dataclass(frozen=True)
class Favorito:
    nome: str
    termos: tuple[str, ...]
    ano_min: int | None = None
    preco_max: int | None = None


@dataclass(frozen=True)
class Config:
    preco_max: int
    preco_min: int
    ano_min: int | None
    km_max: int | None
    cidades: tuple[str, ...]
    palavras_excluir: tuple[str, ...]
    favoritos: tuple[Favorito, ...]
    financiamento: dict
    fontes: dict = field(default_factory=dict)


class ConfigInvalida(ValueError):
    pass


def _favorito(item: dict) -> Favorito:
    if not isinstance(item, dict) or not item.get("nome"):
        raise ConfigInvalida(f"Favorito precisa de 'nome': {item!r}")
    termos = item.get("termos") or [item["nome"]]
    if isinstance(termos, str):
        termos = [termos]
    if not isinstance(termos, list) or not all(isinstance(t, str) for t in termos):
        raise ConfigInvalida(f"'termos' de {item['nome']} deve ser uma lista de textos: {termos!r}")
    return Favorito(
        nome=str(item["nome"]),
        termos=tuple(normalizar(t) for t in termos),
        ano_min=item.get("ano_min"),
        preco_max=item.get("preco_max"),
    )


def carregar(caminho: str | Path) -> Config:
    dados = yaml.safe_load(Path(caminho).read_text(encoding="utf-8")) or {}
    return de_dict(dados)


def de_dict(dados: dict) -> Config:
    busca = dados.get("busca") or {}
    preco_max = busca.get("preco_max")
    if not isinstance(preco_max, int) or preco_max <= 0:
        raise ConfigInvalida("busca.preco_max deve ser um inteiro positivo")
    cidades_cfg = busca.get("cidades") or []
    cidades = tuple(normalizar(c) for c in ([cidades_cfg] if isinstance(cidades_cfg, str) else cidades_cfg))
    if not cidades:
        raise ConfigInvalida("busca.cidades não pode ficar vazio")
    return Config(
        preco_max=preco_max,
        preco_min=int(busca.get("preco_min") or 0),
        ano_min=busca.get("ano_min"),
        km_max=busca.get("km_max"),
        cidades=cidades,
        palavras_excluir=tuple(normalizar(p) for p in busca.get("palavras_excluir") or []),
        favoritos=tuple(_favorito(f) for f in dados.get("favoritos") or []),
        financiamento=dict(dados.get("financiamento") or {}),
        fontes=dict(dados.get("fontes") or {}),
    )
