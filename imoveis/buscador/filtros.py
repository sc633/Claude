"""Filtros da busca, favoritos e ordenação."""
from __future__ import annotations

import re
from collections.abc import Iterable

from .config import Config, Favorito
from .modelos import Imovel
from .texto import normalizar

TIPOS_COM_QUARTO = {"casa", "apartamento"}


def _contem_palavra(texto: str, termo: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(termo)}(?![a-z0-9])", texto) is not None


def passa_filtros(imovel: Imovel, cfg: Config) -> bool:
    """Dado que falta (área, quartos) não elimina o anúncio: muito anúncio vem incompleto."""
    if not cfg.preco_min <= imovel.preco <= cfg.preco_max:
        return False
    if "*" not in cfg.cidades and normalizar(imovel.cidade) not in cfg.cidades:
        return False
    if cfg.tipos and imovel.tipo not in cfg.tipos:
        return False
    if (cfg.quartos_min and imovel.tipo in TIPOS_COM_QUARTO
            and imovel.quartos is not None and imovel.quartos < cfg.quartos_min):
        return False
    if cfg.area_min and imovel.area and imovel.area < cfg.area_min:
        return False
    titulo = normalizar(imovel.titulo)
    return not any(_contem_palavra(titulo, p) for p in cfg.palavras_excluir)


def _casa_favorito(imovel: Imovel, fav: Favorito) -> bool:
    """No favorito o critério é estrito: sem o dado, não casa."""
    if fav.tipos and imovel.tipo not in fav.tipos:
        return False
    if fav.quartos_min and (imovel.quartos or 0) < fav.quartos_min:
        return False
    if fav.area_min and (imovel.area or 0) < fav.area_min:
        return False
    if fav.preco_max and imovel.preco > fav.preco_max:
        return False
    if not fav.termos:
        return True
    texto = normalizar(f"{imovel.titulo} {imovel.bairro}")
    return any(_contem_palavra(texto, t) for t in fav.termos)


def favorito_de(imovel: Imovel, favoritos: Iterable[Favorito]) -> str:
    return next((fav.nome for fav in favoritos if _casa_favorito(imovel, fav)), "")


# Quando o mesmo imóvel vem de mais de uma fonte, fica o da fonte mais direta.
PREFERENCIA_FONTE = ("imobiliarias", "zap", "vivareal", "olx")
# Campos que a fonte escolhida pode não ter e outra tem.
CAMPOS_COMPLEMENTARES = ("foto", "banheiros", "vagas", "condominio", "iptu", "vendedor", "tipo_vendedor")


def _mesmo_imovel(imovel: Imovel) -> tuple | None:
    """Mesmo tipo, preço, área, quartos e bairro: é o mesmo imóvel em portais diferentes.

    Sem área ou bairro não dá para ter certeza; aí cada anúncio fica separado.
    """
    bairro = normalizar(imovel.bairro)
    if not imovel.area or not bairro:
        return None
    return imovel.tipo, imovel.preco, imovel.area, imovel.quartos, bairro, normalizar(imovel.cidade)


def _ordem_fonte(imovel: Imovel) -> int:
    return PREFERENCIA_FONTE.index(imovel.fonte) if imovel.fonte in PREFERENCIA_FONTE else len(PREFERENCIA_FONTE)


def juntar_repetidos(imoveis: Iterable[Imovel]) -> list[Imovel]:
    escolhidos: dict = {}
    for imovel in sorted(imoveis, key=_ordem_fonte):
        chave = _mesmo_imovel(imovel) or imovel.chave
        atual = escolhidos.get(chave)
        escolhidos[chave] = imovel if atual is None else atual.com(
            **{c: getattr(atual, c) or getattr(imovel, c) for c in CAMPOS_COMPLEMENTARES})
    return list(escolhidos.values())


# Área acima disso é erro de digitação no anúncio (ex.: "58900 m²" num apartamento).
AREA_MAX = {"apartamento": 1000, "casa": 10000, "comercial": 50000, "terreno": 1_000_000}


def com_area_plausivel(imovel: Imovel) -> Imovel:
    limite = AREA_MAX.get(imovel.tipo)
    return imovel.com(area=None) if limite and imovel.area and imovel.area > limite else imovel


def aplicar(imoveis: Iterable[Imovel], cfg: Config) -> list[Imovel]:
    """Corrige áreas impossíveis, filtra, remove duplicados (inclusive entre fontes) e marca favoritos."""
    unicos = juntar_repetidos(com_area_plausivel(i) for i in {i.chave: i for i in imoveis}.values())
    filtrados = (i for i in unicos if passa_filtros(i, cfg))
    return [i.com(favorito=favorito_de(i, cfg.favoritos)) for i in filtrados]


def ordenar(imoveis: Iterable[Imovel], cfg: Config) -> list[Imovel]:
    prioridade = {f.nome: n for n, f in enumerate(cfg.favoritos)}
    sem_fav = len(prioridade)
    return sorted(imoveis, key=lambda i: (prioridade.get(i.favorito, sem_fav), i.preco))
