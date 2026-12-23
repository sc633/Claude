"""Lê o desejos.yaml: a lista do que o dono quer comprar."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

PRIORIDADES = {"alta": 1, "media": 2, "média": 2, "baixa": 3}
FONTES_VALIDAS = ("buscape", "zoom")


class ConfigInvalida(ValueError):
    pass


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento e só letras/números separados por espaço."""
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).split())


def _id(nome: str) -> str:
    return normalizar(nome).replace(" ", "-")[:60]


def _lista(valor) -> tuple[str, ...]:
    if valor is None:
        return ()
    if isinstance(valor, str):
        valor = [valor]
    return tuple(normalizar(str(v)) for v in valor if str(v).strip())


def _numero(valor, campo: str, nome: str) -> float | None:
    if valor in (None, ""):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError) as erro:
        raise ConfigInvalida(f"{nome}: '{campo}' precisa ser um número") from erro
    if numero < 0:
        raise ConfigInvalida(f"{nome}: '{campo}' não pode ser negativo")
    return numero


@dataclass(frozen=True)
class Desejo:
    id: str
    nome: str
    categoria: str
    busca: str
    precisa: tuple[str, ...] = ()
    sem: tuple[str, ...] = ()
    link: str = ""
    foto: str = ""
    quantidade: int = 1
    prioridade: int = 2
    preco_alvo: float | None = None
    preco_min: float | None = None
    preco_max: float | None = None
    nota: str = ""
    comprado: bool = False
    # Produto que só existe no link do dono: as ofertas do comparador viram "parecidos".
    exclusivo: bool = False
    preco_link: float | None = None
    # Desejos com o mesmo grupo são opções de uma compra só (ex.: "Garmin 55 ou 165").
    grupo: str = ""


@dataclass(frozen=True)
class Config:
    desejos: tuple[Desejo, ...]
    fontes: tuple[str, ...] = ("buscape",)
    ofertas_por_desejo: int = 8
    categorias: tuple[str, ...] = field(default_factory=tuple)


def _desejo(bruto: dict) -> Desejo:
    nome = str(bruto.get("nome") or "").strip()
    if not nome:
        raise ConfigInvalida("Todo desejo precisa de 'nome'")
    prioridade = str(bruto.get("prioridade") or "media").strip().lower()
    if prioridade not in PRIORIDADES:
        raise ConfigInvalida(f"{nome}: prioridade deve ser alta, media ou baixa")
    link = str(bruto.get("link") or "").strip()
    foto = str(bruto.get("foto") or "").strip()
    return Desejo(
        id=str(bruto.get("id") or _id(nome)),
        nome=nome,
        categoria=str(bruto.get("categoria") or "Outros").strip(),
        busca=str(bruto.get("busca") or nome).strip(),
        precisa=_lista(bruto.get("precisa")),
        sem=_lista(bruto.get("sem")),
        link=link if link.startswith("https://") else "",
        foto=foto if foto.startswith("https://") else "",
        quantidade=max(1, int(bruto.get("quantidade") or 1)),
        prioridade=PRIORIDADES[prioridade],
        preco_alvo=_numero(bruto.get("preco_alvo"), "preco_alvo", nome),
        preco_min=_numero(bruto.get("preco_min"), "preco_min", nome),
        preco_max=_numero(bruto.get("preco_max"), "preco_max", nome),
        nota=str(bruto.get("nota") or "").strip(),
        comprado=bool(bruto.get("comprado", False)),
        exclusivo=bool(bruto.get("exclusivo", False)),
        preco_link=_numero(bruto.get("preco_link"), "preco_link", nome),
        grupo=str(bruto.get("grupo") or "").strip(),
    )


def de_dict(dados: dict) -> Config:
    desejos = tuple(_desejo(d) for d in (dados.get("desejos") or []))
    ids = [d.id for d in desejos]
    repetidos = {i for i in ids if ids.count(i) > 1}
    if repetidos:
        raise ConfigInvalida(f"Desejos com o mesmo id: {', '.join(sorted(repetidos))}")
    fontes = tuple(dados.get("fontes") or ("buscape",))
    invalidas = [f for f in fontes if f not in FONTES_VALIDAS]
    if invalidas:
        raise ConfigInvalida(f"Fontes desconhecidas: {', '.join(invalidas)}")
    return Config(
        desejos=desejos,
        fontes=fontes,
        ofertas_por_desejo=int(dados.get("ofertas_por_desejo") or 8),
        categorias=tuple(dados.get("categorias") or ()),
    )


def carregar(caminho: str | Path) -> Config:
    with open(caminho, encoding="utf-8") as arquivo:
        return de_dict(yaml.safe_load(arquivo) or {})
