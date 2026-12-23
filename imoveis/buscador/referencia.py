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
# Terreno com preço/m² mais de 60% abaixo do normal da cidade: quase sempre é gleba, chacreamento ou
# bairro errado no anúncio (o ZAP põe no "Centro" lotes do Residencial Vale do Sol).
TERRENO_FORA_DO_PADRAO = 0.40


def _comparavel(imovel: Imovel) -> bool:
    """Ágio puxaria a média para baixo; em sítio o m² de 1.000 m² e o de 20 hectares não se comparam."""
    return bool(imovel.preco_m2 and not imovel.aviso and imovel.tipo != "rural")


def _grupos(imoveis: list[Imovel]) -> tuple[dict, dict]:
    por_bairro: dict[tuple, list[int]] = defaultdict(list)
    por_cidade: dict[tuple, list[int]] = defaultdict(list)
    for i in imoveis:
        if _comparavel(i):
            cidade = normalizar(i.cidade)
            por_cidade[(i.tipo, cidade)].append(i.preco_m2)
            if i.bairro:
                por_bairro[(i.tipo, cidade, normalizar(i.bairro))].append(i.preco_m2)
    return por_bairro, por_cidade


def _terreno_fora_do_padrao(imovel: Imovel, na_cidade: list[int]) -> bool:
    return bool(imovel.tipo == "terreno" and imovel.preco_m2 and len(na_cidade) >= AMOSTRA_MIN_CIDADE
                and imovel.preco_m2 < TERRENO_FORA_DO_PADRAO * median(na_cidade))


def sem_favorito_duvidoso(imoveis: list[Imovel]) -> list[Imovel]:
    """Terreno fora do padrão de preço perde o destaque: o bairro do anúncio não é confiável."""
    _, por_cidade = _grupos(imoveis)
    return [i.com(favorito="") if _terreno_fora_do_padrao(i, por_cidade.get((i.tipo, normalizar(i.cidade)), [])) else i
            for i in imoveis]


def _referencia(imovel: Imovel, por_bairro: dict, por_cidade: dict) -> tuple[int | None, str]:
    cidade = normalizar(imovel.cidade)
    bairro = por_bairro.get((imovel.tipo, cidade, normalizar(imovel.bairro)), []) if imovel.bairro else []
    na_cidade = por_cidade.get((imovel.tipo, cidade), [])
    if len(bairro) >= AMOSTRA_MIN_BAIRRO and not _terreno_fora_do_padrao(imovel, na_cidade):
        return round(median(bairro)), "bairro"
    if len(na_cidade) >= AMOSTRA_MIN_CIDADE:
        return round(median(na_cidade)), "cidade"
    return None, ""


def anotar(imoveis: list[Imovel]) -> list[dict]:
    """Dicts dos imóveis com m2_referencia, referencia ('bairro'/'cidade') e abaixo_pct."""
    por_bairro, por_cidade = _grupos(imoveis)
    resultado = []
    for imovel in imoveis:
        ref, onde = _referencia(imovel, por_bairro, por_cidade) if _comparavel(imovel) else (None, "")
        abaixo = round((1 - imovel.preco_m2 / ref) * 100) if ref else None
        resultado.append({**imovel.para_dict(), "m2_referencia": ref, "referencia": onde, "abaixo_pct": abaixo})
    return resultado
