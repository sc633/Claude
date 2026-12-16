"""Mobiauto: página de estoque de uma loja (mobiauto.com.br/comprar/estoque/<loja>-<id>).

Os carros vêm no JSON __NEXT_DATA__ da página (props.pageProps.dealsWithAds).
Itens do tipo "ads" são anúncios patrocinados de outras lojas e são ignorados.
"""
from __future__ import annotations

import json
import logging
import re

from ..modelos import Anuncio
from ..texto import slug

NOME = "mobiauto"
log = logging.getLogger(__name__)
HOST = "mobiauto.com.br"
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
FOTO = "https://image1.mobiauto.com.br/images/api/images/v1.0/{id}/transform/fl_progressive,f_webp,q_70,w_640"
ANUNCIO = "https://www.mobiauto.com.br/comprar/carros/{uf}-{cidade}/{marca}/{modelo}/{ano}/{versao}/detalhes/{id}"


def e_mobiauto(url: str) -> bool:
    return HOST in url


def _foto(deal: dict) -> str:
    imagens = sorted(deal.get("images") or [], key=lambda i: i.get("position", 0))
    return FOTO.format(id=imagens[0]["imageId"]) if imagens and imagens[0].get("imageId") else ""


def converter(deal: dict, vendedor: str) -> Anuncio | None:
    trim = deal.get("trim") or {}
    if trim.get("vehicleType") != "CAR" or deal.get("deal0km") or not deal.get("price") or not deal.get("id"):
        return None
    marca = (trim.get("make") or {}).get("name") or ""
    modelo = (trim.get("model") or {}).get("name") or ""
    ano = (trim.get("model") or {}).get("year") or trim.get("productionYear")
    versao = trim.get("name") or ""
    local = ((deal.get("dealer") or {}).get("location")) or {}
    cidade, uf = local.get("city") or "Sete Lagoas", local.get("state") or "MG"
    url = ANUNCIO.format(uf=slug(uf), cidade=slug(cidade), marca=slug(marca), modelo=slug(modelo),
                         ano=ano or "", versao=slug(versao), id=deal["id"])
    return Anuncio(
        fonte=NOME,
        id=f"mobiauto-{deal['id']}",
        titulo=" ".join(p for p in (marca, modelo, versao, str(ano or "")) if p),
        preco=int(deal["price"]),
        url=url,
        cidade=cidade,
        estado=uf,
        ano=int(ano) if ano else None,
        km=int(deal["km"]) if deal.get("km") else None,
        marca=marca,
        modelo=modelo,
        versao=versao,
        vendedor=vendedor or ((deal.get("dealer") or {}).get("name") or ""),
        tipo_vendedor="loja",
        foto=_foto(deal),
    )


def extrair(html: str, vendedor: str = "") -> list[Anuncio]:
    achado = _NEXT_DATA.search(html)
    if not achado:
        return []
    pagina = (json.loads(achado.group(1)).get("props") or {}).get("pageProps") or {}
    itens = [i.get("deal") or {} for i in pagina.get("dealsWithAds") or [] if i.get("type") != "ads"]
    anuncios = [a for a in (converter(d, vendedor) for d in itens) if a]
    return list({a.chave: a for a in anuncios}.values())


def url_pagina(url_busca: str, pagina: int) -> str:
    """Página 1 é a própria busca; as seguintes usam /pagina-N (?page=N é ignorado pelo site)."""
    return url_busca if pagina == 1 else f"{url_busca.rstrip('/')}/pagina-{pagina}"


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    """Busca por cidade (ex.: /comprar/carros/mg-sete-lagoas), página a página."""
    resultado: list[Anuncio] = []
    vistos: set[str] = set()
    falhas: list[Exception] = []
    for n, url_busca in enumerate(opcoes.get("urls") or [], start=1):
        for pagina in range(1, int(opcoes.get("paginas", 5)) + 1):
            try:
                html = cliente.get(url_pagina(url_busca, pagina))
                if pagina == 1:
                    debug(f"{NOME}-u{n}-p1.html", html)
                novos = [a for a in extrair(html) if a.chave not in vistos]
            except Exception as erro:
                falhas.append(erro)
                log.warning("Mobiauto URL %d parou na página %d (%s)", n, pagina, erro)
                break
            if not novos:
                break
            vistos.update(a.chave for a in novos)
            resultado.extend(novos)
    if not resultado and falhas:
        raise falhas[0]
    return resultado
