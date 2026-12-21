"""Avisos nos anúncios suspeitos: repasse de consórcio, preço que é só a entrada, loja com alerta.

O site mostra o aviso em destaque no cartão. Nenhum anúncio é escondido.
"""
from __future__ import annotations

import re
from statistics import median

from . import catalogo_lojas
from .modelos import Anuncio
from .texto import normalizar

REPASSE = "Pode ser repasse ou consórcio: o preço pode ser só a entrada. Leia o anúncio e some as parcelas."
MUITO_BARATO = "Preço muito abaixo de carros iguais: confira se não é só a entrada ou repasse."
_PALAVRAS_REPASSE = re.compile(r"\b(repasse|repasso|consorcio|carta contemplada|entrada|parcelas?)\b|\b\d{2,3} ?x ?(r\$ ?)?\d")
FATOR_SUSPEITO = 0.65  # abaixo de 65% da mediana de carros iguais
MINIMO_COMPARAVEIS = 4


def _grupo(a: Anuncio) -> tuple[str, str, int] | None:
    modelo = normalizar(a.modelo).split()
    if not modelo or not a.ano:
        return None
    return normalizar(a.marca), modelo[0], a.ano


def medianas(anuncios: list[Anuncio], minimo: int = MINIMO_COMPARAVEIS) -> dict[tuple, float]:
    grupos: dict[tuple, list[int]] = {}
    for a in anuncios:
        g = _grupo(a)
        if g:
            grupos.setdefault(g, []).append(a.preco)
    return {g: median(p) for g, p in grupos.items() if len(p) >= minimo}


def aviso_de(a: Anuncio, medianas: dict[tuple, float], catalogo: list[dict]) -> str:
    loja = catalogo_lojas._achar(a.vendedor, catalogo) if a.vendedor else None
    if loja and loja.get("alerta"):
        return loja["alerta"]
    if _PALAVRAS_REPASSE.search(normalizar(f"{a.titulo} {a.versao}")):
        return REPASSE
    mediana = medianas.get(_grupo(a))
    if mediana and a.preco < mediana * FATOR_SUSPEITO:
        return MUITO_BARATO
    return ""


def marcar(anuncios: list[Anuncio], catalogo: list[dict]) -> list[Anuncio]:
    por_grupo = medianas(anuncios)
    return [a.com(aviso=aviso_de(a, por_grupo, catalogo)) for a in anuncios]
