"""Chaves na Mão: JSON-LD (RealEstateListing) das páginas de busca, até 30 imóveis por página.

O robots.txt do site proíbe endereços com "?" (inclusive a paginação). Por isso o leitor parte da
página da cidade e segue só as páginas próprias que ela aponta (por quartos e por bairro).
"""
from __future__ import annotations

import json
import logging
import re
from urllib.parse import urljoin, urlsplit

from ..modelos import Imovel
from ..texto import area_de, para_int, tipo_de, titulo_montado

NOME = "chavesnamao"
log = logging.getLogger(__name__)
PAGINAS_PADRAO = 30
BLOQUEIO = frozenset({403, 429})  # bloqueou: para, sem insistir
_LD_JSON = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL | re.I)
_ID = re.compile(r"/id-(\d+)/")
# Bloco do mapa: tem a área e as vagas, que muitas vezes faltam no JSON-LD.
_PREVIA = re.compile(r'"listingPreview":(\{[^{}]*\})')


class PaginaInesperada(ValueError):
    pass


def _listagem(html: str) -> dict:
    for bloco in _LD_JSON.findall(html):
        try:
            dados = json.loads(bloco)
        except ValueError:
            continue
        if isinstance(dados, dict) and dados.get("@type") == "RealEstateListing":
            ofertas = dados.get("offers")
            return ofertas if isinstance(ofertas, dict) else {}
    raise PaginaInesperada("Chaves na Mão: lista de imóveis não encontrada (layout novo?)")


def converter(oferta: dict) -> Imovel | None:
    casa = oferta.get("itemOffered") if isinstance(oferta.get("itemOffered"), dict) else {}
    url, preco = str(oferta.get("url") or ""), para_int(oferta.get("price"))
    codigo = _ID.search(url)
    if not codigo or not preco:
        return None
    endereco = casa.get("address") if isinstance(casa.get("address"), dict) else {}
    # O site põe o bairro em addressLocality e "Cidade, UF" em addressRegion.
    cidade, _, estado = str(endereco.get("addressRegion") or "").partition(",")
    bairro = str(endereco.get("addressLocality") or "")
    piso = casa.get("floorSize") if isinstance(casa.get("floorSize"), dict) else {}
    area, quartos = area_de(piso.get("value") or piso.get("unitText")), para_int(casa.get("numberOfBedrooms"))
    titulo = " ".join(str(oferta.get("name") or "").split())
    tipo = tipo_de(urlsplit(url).path.removeprefix("/imovel/").replace("-", " "), titulo)
    vendedor = oferta.get("offeredBy") if isinstance(oferta.get("offeredBy"), dict) else {}
    return Imovel(
        fonte=NOME, id=codigo.group(1), titulo=titulo or titulo_montado(tipo, quartos, area, bairro),
        preco=preco, url=url, tipo=tipo, cidade=cidade.strip(), estado=estado.strip(), bairro=bairro,
        area=area, quartos=quartos, banheiros=para_int(casa.get("numberOfBathroomsTotal")),
        vendedor=str(vendedor.get("name") or ""), tipo_vendedor="imobiliaria" if vendedor.get("name") else "",
        foto=str(casa.get("image") or ""),
    )


def _previas(html: str) -> dict[str, dict]:
    previas = {}
    for bloco in _PREVIA.findall(html.replace('\\"', '"')):
        try:
            dados = json.loads(bloco)
        except ValueError:
            continue
        previas[str(dados.get("id"))] = dados
    return previas


def _completar(imovel: Imovel, previa: dict) -> Imovel:
    return imovel.com(area=imovel.area or area_de(previa.get("area")),
                      vagas=imovel.vagas or para_int(previa.get("garages")))


def extrair(html: str) -> tuple[list[Imovel], int]:
    """Imóveis da página e o total que o site diz ter nessa busca."""
    lista = _listagem(html)
    itens = [i for i in lista.get("itemListElement") or [] if isinstance(i, dict)]
    previas = _previas(html)
    imoveis = [_completar(i, previas.get(i.id, {})) for i in map(converter, itens) if i]
    return imoveis, para_int(lista.get("numberOfItems")) or 0


def paginas_ligadas(html: str, url_cidade: str) -> list[str]:
    """Páginas filhas da cidade (quartos, bairros) citadas no HTML, sem '?'."""
    caminho = re.escape(urlsplit(url_cidade).path)
    achados = re.findall(rf"{caminho}[a-z0-9-]+/(?=[\"'\\])", html)
    return [urljoin(url_cidade, c) for c in dict.fromkeys(achados)]


def _coletar_cidade(cliente, url_cidade: str, limite: int, debug) -> list[Imovel]:
    achados: dict[str, Imovel] = {}
    fila, visitadas, total = [url_cidade], 0, 0
    conhecidas = {url_cidade}
    while fila and visitadas < limite:
        url = fila.pop(0)
        try:
            html = cliente.get(url, parar_em=BLOQUEIO)
            imoveis, total_pagina = extrair(html)
        except Exception as erro:
            if not achados:
                raise
            log.warning("Chaves na Mão parou em %s (%s); %d imóveis até aqui", url, erro, len(achados))
            break
        if visitadas == 0:
            total = total_pagina
            debug(f"{NOME}-{urlsplit(url).path.strip('/').replace('/', '-')}.html", html)
        visitadas += 1
        for imovel in imoveis:  # a mesma casa sai em várias páginas; fica a versão com área
            if imovel.id not in achados or not achados[imovel.id].area:
                achados[imovel.id] = imovel
        if total and len(achados) >= total:
            break
        novas = [p for p in paginas_ligadas(html, url_cidade) if p not in conhecidas]
        conhecidas.update(novas)
        fila.extend(novas)
    log.info("Chaves na Mão %s: %d de %d imóveis em %d páginas", url_cidade, len(achados), total, visitadas)
    return list(achados.values())


def coletar(cliente, opcoes: dict, debug) -> list[Imovel]:
    resultado: dict[str, Imovel] = {}
    falhas: list[Exception] = []
    for url in opcoes.get("urls") or []:
        try:
            achados = _coletar_cidade(cliente, url, int(opcoes.get("paginas") or PAGINAS_PADRAO), debug)
        except Exception as erro:
            log.warning("Chaves na Mão: %s ignorada (%s)", url, erro)
            falhas.append(erro)
            continue
        resultado.update({i.id: i for i in achados})
    if not resultado and falhas:
        raise falhas[0]
    return list(resultado.values())
