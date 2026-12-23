"""Filtros da busca, favoritos e ordenação."""
from __future__ import annotations

import re
from collections.abc import Iterable

from . import avisos
from .config import Config, Favorito
from .modelos import Imovel
from .texto import normalizar

TIPOS_COM_QUARTO = {"casa", "apartamento"}


def _contem_palavra(texto: str, termo: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(termo)}(?![a-z0-9])", texto) is not None


def passa_filtros(imovel: Imovel, cfg: Config) -> bool:
    """Dado que falta (área, quartos) não elimina o anúncio: muito anúncio vem incompleto."""
    regra = cfg.regra(imovel.tipo)
    if not cfg.preco_min <= imovel.preco <= regra.preco_max:
        return False
    if "*" not in regra.cidades and normalizar(imovel.cidade) not in regra.cidades:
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


# "Nossa Senhora do Carmo II", "Bela Vista l": o mesmo bairro com número de etapa.
_ETAPA = r"( (i{1,3}|l{1,3}|\d+))?"


def _no_bairro(imovel: Imovel, bairros: tuple[str, ...]) -> bool:
    """Bairro do anúncio é um dos da lista. Sem bairro informado, procura o nome no título."""
    bairro = normalizar(imovel.bairro)
    if bairro:
        return any(re.fullmatch(re.escape(b) + _ETAPA, bairro) for b in bairros)
    titulo = normalizar(imovel.titulo)
    return any(_contem_palavra(titulo, b) for b in bairros)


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
    if fav.bairros and not _no_bairro(imovel, fav.bairros):
        return False
    if not fav.termos:
        return True
    texto = normalizar(f"{imovel.titulo} {imovel.bairro}")
    return any(_contem_palavra(texto, t) for t in fav.termos)


def favorito_de(imovel: Imovel, favoritos: Iterable[Favorito]) -> str:
    return next((fav.nome for fav in favoritos if _casa_favorito(imovel, fav)), "")


# Quando o mesmo imóvel vem de mais de uma fonte, fica o da fonte mais direta.
PREFERENCIA_FONTE = ("imobiliarias", "zap", "vivareal", "chavesnamao", "olx")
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


def _mesmo_anuncio(imovel: Imovel) -> tuple | None:
    """Mesma fonte, título, preço e área: o anunciante publicou o mesmo imóvel de novo."""
    titulo = normalizar(imovel.titulo)
    if not titulo or not imovel.area:
        return None
    return imovel.fonte, titulo, imovel.preco, imovel.area


def _chave_repetido(imovel: Imovel) -> tuple | str:
    return _mesmo_imovel(imovel) or _mesmo_anuncio(imovel) or imovel.chave


def sem_os_ja_presentes(guardados: Iterable[Imovel], atuais: Iterable[Imovel]) -> list[Imovel]:
    """Tira dos anúncios guardados do histórico os que já vieram agora (mesmo com outro código)."""
    presentes = {_chave_repetido(i) for i in atuais}
    return [i for i in guardados if _chave_repetido(i) not in presentes]


def _ordem_fonte(imovel: Imovel) -> int:
    return PREFERENCIA_FONTE.index(imovel.fonte) if imovel.fonte in PREFERENCIA_FONTE else len(PREFERENCIA_FONTE)


def juntar_repetidos(imoveis: Iterable[Imovel]) -> list[Imovel]:
    escolhidos: dict = {}
    for imovel in sorted(imoveis, key=_ordem_fonte):
        chave = _chave_repetido(imovel)
        atual = escolhidos.get(chave)
        escolhidos[chave] = imovel if atual is None else atual.com(
            **{c: getattr(atual, c) or getattr(imovel, c) for c in CAMPOS_COMPLEMENTARES})
    return list(escolhidos.values())


# Área acima disso é erro de digitação no anúncio (ex.: "58900 m²" num apartamento).
AREA_MAX = {"apartamento": 1000, "casa": 10000, "comercial": 50000, "terreno": 1_000_000}


# Abaixo disso, num terreno é a medida da frente ("12"); num sítio, a área da casa.
AREA_MIN = {"terreno": 50, "rural": 500}
# Condomínio (mensal) e IPTU acima disso são outro valor digitado no campo errado.
CUSTO_MAX = 10000
CUSTO_MAX_FRACAO_PRECO = 0.02


def _custo_plausivel(valor: int | None, preco: int) -> int | None:
    if not valor or valor > CUSTO_MAX or valor > preco * CUSTO_MAX_FRACAO_PRECO:
        return None
    return valor


def com_dados_plausiveis(imovel: Imovel) -> Imovel:
    """Descarta área, condomínio e IPTU impossíveis (erro de digitação no anúncio)."""
    area = imovel.area if imovel.area and AREA_MIN.get(imovel.tipo, 0) <= imovel.area <= AREA_MAX.get(imovel.tipo, imovel.area) else None
    limpo = imovel.com(area=area, condominio=_custo_plausivel(imovel.condominio, imovel.preco),
                       iptu=_custo_plausivel(imovel.iptu, imovel.preco))
    # Terreno não tem quarto: uma fonte manda 0 e outra nada, e o mesmo lote pareceria dois.
    return limpo.com(quartos=None, banheiros=None, vagas=None) if limpo.tipo == "terreno" else limpo


def aplicar(imoveis: Iterable[Imovel], cfg: Config) -> list[Imovel]:
    """Corrige dados impossíveis, filtra, remove duplicados (inclusive entre fontes), marca favoritos e avisos."""
    unicos = juntar_repetidos(com_dados_plausiveis(i) for i in {i.chave: i for i in imoveis}.values())
    filtrados = (i for i in unicos if passa_filtros(i, cfg))
    return [i.com(favorito=favorito_de(i, cfg.favoritos), aviso=avisos.aviso_de(i)) for i in filtrados]


def ordenar(imoveis: Iterable[Imovel], cfg: Config) -> list[Imovel]:
    prioridade = {f.nome: n for n, f in enumerate(cfg.favoritos)}
    sem_fav = len(prioridade)
    return sorted(imoveis, key=lambda i: (prioridade.get(i.favorito, sem_fav), i.preco))
