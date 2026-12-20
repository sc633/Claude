"""Referência de preço: compara o preço/m² com a mediana de imóveis parecidos.

Mesmo tipo e bairro quando o bairro tem amostra suficiente; senão, mesmo tipo e cidade.
"""
from __future__ import annotations

from collections import defaultdict
from statistics import median

from .modelos import Imovel
from .texto import normalizar

AMOSTRA_MIN_BAIRRO = 4
AMOSTRA_MIN_CIDADE = 5


def _grupos(imoveis: list[Imovel]) -> tuple[dict, dict]:
    por_bairro: dict[tuple, list[int]] = defaultdict(list)
    por_cidade: dict[tuple, list[int]] = defaultdict(list)
    for i in imoveis:
        if i.preco_m2 and not i.aviso:  # preço de ágio puxaria a média para baixo
            cidade = normalizar(i.cidade)
            por_cidade[(i.tipo, cidade)].append(i.preco_m2)
            if i.bairro:
                por_bairro[(i.tipo, cidade, normalizar(i.bairro))].append(i.preco_m2)
    return por_bairro, por_cidade


def _referencia(imovel: Imovel, por_bairro: dict, por_cidade: dict) -> tuple[int | None, str]:
    cidade = normalizar(imovel.cidade)
    bairro = por_bairro.get((imovel.tipo, cidade, normalizar(imovel.bairro)), []) if imovel.bairro else []
    if len(bairro) >= AMOSTRA_MIN_BAIRRO:
        return round(median(bairro)), "bairro"
    na_cidade = por_cidade.get((imovel.tipo, cidade), [])
    if len(na_cidade) >= AMOSTRA_MIN_CIDADE:
        return round(median(na_cidade)), "cidade"
    return None, ""


def anotar(imoveis: list[Imovel]) -> list[dict]:
    """Dicts dos imóveis com m2_referencia, referencia ('bairro'/'cidade') e abaixo_pct."""
    por_bairro, por_cidade = _grupos(imoveis)
    resultado = []
    for imovel in imoveis:
        comparavel = imovel.preco_m2 and not imovel.aviso
        ref, onde = _referencia(imovel, por_bairro, por_cidade) if comparavel else (None, "")
        abaixo = round((1 - imovel.preco_m2 / ref) * 100) if ref else None
        resultado.append({**imovel.para_dict(), "m2_referencia": ref, "referencia": onde, "abaixo_pct": abaixo})
    return resultado
