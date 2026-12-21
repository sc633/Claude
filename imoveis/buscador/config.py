"""Leitura e validação da configuração."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .texto import TIPOS, normalizar


@dataclass(frozen=True)
class Favorito:
    nome: str
    termos: tuple[str, ...] = ()  # palavras no título/bairro; vazio = qualquer
    bairros: tuple[str, ...] = ()  # nomes de bairro; vazio = qualquer
    tipos: tuple[str, ...] = ()  # vazio = qualquer tipo
    quartos_min: int | None = None
    area_min: int | None = None
    preco_max: int | None = None


@dataclass(frozen=True)
class Config:
    preco_max: int
    preco_min: int
    cidades: tuple[str, ...]
    tipos: tuple[str, ...]
    quartos_min: int | None
    area_min: int | None
    palavras_excluir: tuple[str, ...]
    favoritos: tuple[Favorito, ...]
    financiamento: dict
    fontes: dict = field(default_factory=dict)


class ConfigInvalida(ValueError):
    pass


def _lista(valor, onde: str) -> list[str]:
    if valor is None:
        return []
    if isinstance(valor, str):
        valor = [valor]
    if not isinstance(valor, list) or not all(isinstance(v, str) for v in valor):
        raise ConfigInvalida(f"{onde} deve ser uma lista de textos: {valor!r}")
    return valor


def _tipos(valor, onde: str) -> tuple[str, ...]:
    tipos = tuple(normalizar(t) for t in _lista(valor, onde))
    desconhecidos = [t for t in tipos if t not in TIPOS]
    if desconhecidos:
        raise ConfigInvalida(f"{onde}: tipo desconhecido {desconhecidos}; use {', '.join(TIPOS)}")
    return tipos


def _favorito(item: dict) -> Favorito:
    if not isinstance(item, dict) or not item.get("nome"):
        raise ConfigInvalida(f"Favorito precisa de 'nome': {item!r}")
    nome = str(item["nome"])
    return Favorito(
        nome=nome,
        termos=tuple(normalizar(t) for t in _lista(item.get("termos"), f"termos de {nome}")),
        bairros=tuple(normalizar(b) for b in _lista(item.get("bairros"), f"bairros de {nome}")),
        tipos=_tipos(item.get("tipos"), f"tipos de {nome}"),
        quartos_min=item.get("quartos_min"),
        area_min=item.get("area_min"),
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
    cidades = tuple(normalizar(c) for c in _lista(busca.get("cidades"), "busca.cidades"))
    if not cidades:
        raise ConfigInvalida("busca.cidades não pode ficar vazio")
    return Config(
        preco_max=preco_max,
        preco_min=int(busca.get("preco_min") or 0),
        cidades=cidades,
        tipos=_tipos(busca.get("tipos"), "busca.tipos"),
        quartos_min=busca.get("quartos_min"),
        area_min=busca.get("area_min"),
        palavras_excluir=tuple(normalizar(p) for p in _lista(busca.get("palavras_excluir"), "busca.palavras_excluir")),
        favoritos=tuple(_favorito(f) for f in dados.get("favoritos") or []),
        financiamento=dict(dados.get("financiamento") or {}),
        fontes=dict(dados.get("fontes") or {}),
    )
