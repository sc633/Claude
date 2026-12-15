"""Filtros da busca, favoritos e ordenação."""
from __future__ import annotations

import re
from collections.abc import Iterable

from .config import Config, Favorito
from .modelos import Anuncio
from .texto import normalizar


def _texto_busca(anuncio: Anuncio) -> str:
    # No Instagram a "versão" é a legenda inteira ("aceitamos troca: Gol, Onix"): não serve para favorito.
    versao = "" if anuncio.fonte == "instagram" else anuncio.versao
    return normalizar(" ".join((anuncio.titulo, anuncio.marca, anuncio.modelo, versao)))


def _contem_palavra(texto: str, termo: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(termo)}(?![a-z0-9])", texto) is not None


def passa_filtros(anuncio: Anuncio, cfg: Config) -> bool:
    if not cfg.preco_min <= anuncio.preco <= cfg.preco_max:
        return False
    if "*" not in cfg.cidades and normalizar(anuncio.cidade) not in cfg.cidades:
        return False
    if cfg.ano_min and anuncio.ano and anuncio.ano < cfg.ano_min:
        return False
    if cfg.km_max and anuncio.km and anuncio.km > cfg.km_max:
        return False
    titulo = normalizar(anuncio.titulo)
    return not any(_contem_palavra(titulo, p) for p in cfg.palavras_excluir)


def favorito_de(anuncio: Anuncio, favoritos: Iterable[Favorito]) -> str:
    texto = _texto_busca(anuncio)
    for fav in favoritos:
        if fav.ano_min and (anuncio.ano or 0) < fav.ano_min:
            continue
        if fav.preco_max and anuncio.preco > fav.preco_max:
            continue
        if any(_contem_palavra(texto, t) for t in fav.termos):
            return fav.nome
    return ""


def aplicar(anuncios: Iterable[Anuncio], cfg: Config) -> list[Anuncio]:
    """Filtra, remove duplicados e marca favoritos."""
    unicos = {a.chave: a for a in anuncios}
    filtrados = (a for a in unicos.values() if passa_filtros(a, cfg))
    return [a.com(favorito=favorito_de(a, cfg.favoritos)) for a in filtrados]


def ordenar(anuncios: Iterable[Anuncio], cfg: Config) -> list[Anuncio]:
    prioridade = {f.nome: i for i, f in enumerate(cfg.favoritos)}
    sem_fav = len(prioridade)
    return sorted(anuncios, key=lambda a: (prioridade.get(a.favorito, sem_fav), a.preco))
