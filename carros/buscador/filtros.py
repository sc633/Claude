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


# Quando o mesmo carro vem de mais de uma fonte, fica o da fonte mais direta.
PREFERENCIA_FONTE = ("lojas", "mobiauto", "webmotors", "olx", "instagram")


def _mesmo_carro(anuncio: Anuncio) -> tuple | None:
    """Mesma loja, ano e preço: é o mesmo carro anunciado em lugares diferentes."""
    vendedor = normalizar(anuncio.vendedor)
    if not vendedor or not anuncio.ano:
        return None
    return vendedor, anuncio.ano, anuncio.preco


def _mesma_ficha(anuncio: Anuncio) -> tuple | None:
    """Mesma marca, modelo, ano, preço e km: o mesmo carro, mesmo sem o nome da loja (OLX)."""
    modelo = normalizar(anuncio.modelo).split()
    if not (anuncio.km and anuncio.ano and modelo):
        return None
    return "ficha", normalizar(anuncio.marca), modelo[0], anuncio.ano, anuncio.preco, anuncio.km


def _ordem_fonte(anuncio: Anuncio) -> int:
    return PREFERENCIA_FONTE.index(anuncio.fonte) if anuncio.fonte in PREFERENCIA_FONTE else len(PREFERENCIA_FONTE)


def juntar_repetidos(anuncios: Iterable[Anuncio]) -> list[Anuncio]:
    escolhidos: dict[str, Anuncio] = {}
    dono_da_chave: dict[tuple, str] = {}  # chave de semelhança -> anúncio escolhido
    for anuncio in sorted(anuncios, key=_ordem_fonte):
        chaves = [c for c in (_mesmo_carro(anuncio), _mesma_ficha(anuncio)) if c]
        alvo = next((dono_da_chave[c] for c in chaves if c in dono_da_chave), None)
        if alvo is None:
            escolhidos[anuncio.chave] = anuncio
            alvo = anuncio.chave
        else:
            atual = escolhidos[alvo]
            escolhidos[alvo] = atual.com(  # completa o escolhido com o que só a outra fonte tinha
                foto=atual.foto or anuncio.foto, km=atual.km or anuncio.km,
                marca=atual.marca or anuncio.marca, modelo=atual.modelo or anuncio.modelo,
                vendedor=atual.vendedor or anuncio.vendedor,
            )
        for c in chaves:
            dono_da_chave.setdefault(c, alvo)
    return list(escolhidos.values())


def aplicar(anuncios: Iterable[Anuncio], cfg: Config) -> list[Anuncio]:
    """Filtra, remove duplicados (inclusive entre fontes) e marca favoritos."""
    unicos = juntar_repetidos({a.chave: a for a in anuncios}.values())
    filtrados = (a for a in unicos if passa_filtros(a, cfg))
    return [a.com(favorito=favorito_de(a, cfg.favoritos)) for a in filtrados]


def ordenar(anuncios: Iterable[Anuncio], cfg: Config) -> list[Anuncio]:
    prioridade = {f.nome: i for i, f in enumerate(cfg.favoritos)}
    sem_fav = len(prioridade)
    return sorted(anuncios, key=lambda a: (prioridade.get(a.favorito, sem_fav), a.preco))
