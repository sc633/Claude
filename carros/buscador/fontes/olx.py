"""OLX: lê o JSON __NEXT_DATA__ embutido na página de busca."""
from __future__ import annotations

import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..modelos import Anuncio
from ..texto import ano_de, para_int

NOME = "olx"
_NEXT_DATA = re.compile(
    r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL
)


class PaginaInesperada(ValueError):
    pass


def url_pagina(url_busca: str, pagina: int) -> str:
    partes = urlsplit(url_busca)
    params = [(k, v) for k, v in parse_qsl(partes.query) if k != "o"]
    if pagina > 1:
        params.append(("o", str(pagina)))
    return urlunsplit(partes._replace(query=urlencode(params)))


def _buscar_lista_anuncios(no):
    """Procura recursivamente uma lista de dicts com 'listId' e 'subject'."""
    if isinstance(no, list):
        if any(isinstance(i, dict) and "listId" in i and "subject" in i for i in no):
            return no
        for filho in no:
            achado = _buscar_lista_anuncios(filho)
            if achado is not None:
                return achado
    elif isinstance(no, dict):
        for filho in no.values():
            achado = _buscar_lista_anuncios(filho)
            if achado is not None:
                return achado
    return None


def _propriedades(ad: dict) -> dict:
    return {
        str(p.get("name")): p.get("value")
        for p in ad.get("properties") or []
        if isinstance(p, dict)
    }


def _local(ad: dict) -> tuple[str, str]:
    det = ad.get("locationDetails") or {}
    if det.get("municipality"):
        return str(det["municipality"]), str(det.get("uf") or "")
    texto = str(ad.get("location") or "")
    partes = [p.strip() for p in re.split(r"[,\-]", texto) if p.strip()]
    if len(partes) >= 2 and len(partes[-1]) == 2:
        return partes[-2], partes[-1]
    return (partes[0] if partes else ""), ""


def converter(ad: dict) -> Anuncio | None:
    preco = para_int(ad.get("price"))
    if not ad.get("listId") or not preco or not ad.get("url"):
        return None
    props = _propriedades(ad)
    cidade, estado = _local(ad)
    imagens = ad.get("images") or []
    foto = (imagens[0].get("original") if imagens and isinstance(imagens[0], dict) else "") or ad.get("thumbnail") or ""
    return Anuncio(
        fonte=NOME,
        id=str(ad["listId"]),
        titulo=str(ad.get("subject") or ad.get("title") or ""),
        preco=preco,
        url=str(ad["url"]),
        cidade=cidade,
        estado=estado,
        ano=ano_de(props.get("regdate")),
        km=para_int(props.get("mileage")),
        marca=str(props.get("vehicle_brand") or ""),
        modelo=str(props.get("vehicle_model") or ""),
        versao=str(props.get("vehicle_version") or ""),
        tipo_vendedor="loja" if ad.get("professionalAd") else "particular",
        foto=str(foto),
    )


def extrair(html: str) -> list[Anuncio]:
    achado = _NEXT_DATA.search(html)
    if not achado:
        raise PaginaInesperada("OLX: __NEXT_DATA__ não encontrado (bloqueio ou layout novo)")
    lista = _buscar_lista_anuncios(json.loads(achado.group(1))) or []
    return [a for a in (converter(ad) for ad in lista if isinstance(ad, dict)) if a]


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    resultado: list[Anuncio] = []
    for url_busca in opcoes.get("urls") or []:
        for pagina in range(1, int(opcoes.get("paginas", 5)) + 1):
            html = cliente.get(url_pagina(url_busca, pagina))
            if pagina == 1:
                debug(f"{NOME}-p1.html", html)
            anuncios = extrair(html)
            resultado.extend(anuncios)
            if not anuncios:
                break
    return resultado
