"""OLX: lê o JSON __NEXT_DATA__ embutido na página de busca."""
from __future__ import annotations

import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import logging

from ..http import ErroHttp
from ..modelos import Anuncio
from ..texto import ano_de, para_int

NOME = "olx"
log = logging.getLogger(__name__)
_NEXT_DATA = re.compile(
    r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL
)
# Next.js App Router: os dados vêm em pedaços self.__next_f.push([1,"..."])
_NEXT_F = re.compile(r'self\.__next_f\.push\(\[\d+,\s*("(?:[^"\\]|\\.)*")\]\)', re.DOTALL)
_ADS = re.compile(r'"ads":\s*\[')


class PaginaInesperada(ValueError):
    pass


# A OLX responde 403 quando barra o robô: tentar de novo só insiste e atrasa a publicação.
BLOQUEIO = frozenset({403})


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
    preco = para_int(ad.get("price") or ad.get("priceValue"))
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


def _listas_rsc(html: str) -> list:
    """Decodifica o payload RSC e devolve as listas que seguem cada '"ads":['."""
    payload = "".join(json.loads(pedaco) for pedaco in _NEXT_F.findall(html))
    decodificador = json.JSONDecoder()
    listas = []
    for achado in _ADS.finditer(payload):
        try:
            lista, _ = decodificador.raw_decode(payload, achado.end() - 1)
        except ValueError:
            continue
        listas.append(lista)
    return listas


def anuncios_brutos(html: str) -> list[dict]:
    achado = _NEXT_DATA.search(html)
    if achado:
        lista = _buscar_lista_anuncios(json.loads(achado.group(1))) or []
    else:
        listas = _listas_rsc(html)
        if not listas:
            raise PaginaInesperada("OLX: dados dos anúncios não encontrados (bloqueio ou layout novo)")
        lista = [ad for sub in listas if isinstance(sub, list) for ad in sub]
    return [ad for ad in lista or [] if isinstance(ad, dict)]


def extrair(html: str) -> list[Anuncio]:
    return [a for a in (converter(ad) for ad in anuncios_brutos(html)) if a]


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    """Lê cada URL página a página. Bloqueio (403) encerra tudo; outro erro, só aquela URL. O que já veio fica."""
    resultado: list[Anuncio] = []
    vistos: set[str] = set()
    falhas: list[Exception] = []
    for n, entrada in enumerate(opcoes.get("urls") or [], start=1):
        url_busca = entrada["url"] if isinstance(entrada, dict) else entrada
        paginas = int((entrada.get("paginas") if isinstance(entrada, dict) else None) or opcoes.get("paginas", 5))
        for pagina in range(1, paginas + 1):
            try:
                html = cliente.get(url_pagina(url_busca, pagina), parar_em=BLOQUEIO)
                if pagina <= 2:
                    debug(f"{NOME}-u{n}-p{pagina}.html", html)
                novos = [a for a in extrair(html) if a.id not in vistos]
            except Exception as erro:  # bloqueio, captcha ou página em outro formato
                falhas.append(erro)
                log.warning("OLX URL %d parou na página %d (%s); %d anúncios até aqui", n, pagina, erro, len(resultado))
                if isinstance(erro, ErroHttp) and "HTTP 403" in str(erro):  # barrou o robô: não tenta outra cidade
                    if not resultado:
                        raise
                    return resultado
                break
            if not novos:  # página vazia ou repetida: acabou
                break
            vistos.update(a.id for a in novos)
            resultado.extend(novos)
    if not resultado and falhas:
        raise falhas[0]
    return resultado
