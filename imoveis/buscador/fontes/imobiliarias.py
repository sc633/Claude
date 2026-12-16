"""Sites de imobiliárias: lê dados estruturados schema.org (JSON-LD) dos imóveis."""
from __future__ import annotations

import hashlib
import json
import logging
import re
from urllib.parse import urljoin, urlsplit

from ..modelos import Imovel
from ..texto import area_de, para_int, tipo_de

NOME = "imobiliarias"
log = logging.getLogger(__name__)
CIDADE_PADRAO = "Sete Lagoas"
TIPOS_LD = {
    "house": "casa", "singlefamilyresidence": "casa",
    "apartment": "apartamento", "apartmentcomplex": "apartamento",
    "residence": "", "accommodation": "", "realestatelisting": "", "product": "", "offer": "",
}
# Onde o imóvel em si costuma estar dentro de um RealEstateListing/Offer.
_SUB_ENTIDADES = ("mainEntity", "about", "itemOffered")
_LD_JSON = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL | re.I)


def _objetos(no):
    """Achata @graph, listas e ItemList em uma sequência de objetos."""
    if isinstance(no, list):
        for item in no:
            yield from _objetos(item)
    elif isinstance(no, dict):
        yield no
        for chave in ("@graph", "itemListElement"):
            if chave in no:
                yield from _objetos(no[chave])
        if isinstance(no.get("item"), dict):
            yield from _objetos(no["item"])


def _tipos(obj: dict) -> list[str]:
    tipo = obj.get("@type")
    return [str(t).lower() for t in (tipo if isinstance(tipo, list) else [tipo]) if t]


def _junto(obj: dict) -> dict:
    """Mescla o anúncio com o imóvel descrito dentro dele (o anúncio prevalece)."""
    dados = dict(obj)
    for chave in _SUB_ENTIDADES:
        sub = obj.get(chave)
        if isinstance(sub, dict):
            dados = {**sub, **dados, "@type": _tipos(sub) + _tipos(dados)}
    return dados


def _texto(no) -> str:
    return str(no.get("name") or "") if isinstance(no, dict) else str(no or "")


def _valor(no):
    return no.get("value") if isinstance(no, dict) else no


def _preco(obj: dict) -> int | None:
    ofertas = obj.get("offers")
    if isinstance(ofertas, list):
        ofertas = ofertas[0] if ofertas else {}
    if isinstance(ofertas, dict):
        return para_int(ofertas.get("price") or ofertas.get("lowPrice"))
    return para_int(obj.get("price"))


def _foto(obj: dict) -> str:
    imagem = obj.get("image") or obj.get("photo")
    if isinstance(imagem, list):
        imagem = imagem[0] if imagem else ""
    if isinstance(imagem, dict):
        imagem = imagem.get("url") or imagem.get("contentUrl") or ""
    return str(imagem or "")


def _tipo(tipos: list[str], nome: str) -> str:
    do_ld = next((TIPOS_LD[t] for t in tipos if TIPOS_LD.get(t)), "")
    return do_ld or tipo_de(nome)


def converter(obj: dict, url_pagina: str, vendedor: str, cidade_padrao: str) -> Imovel | None:
    dados = _junto(obj)
    tipos = _tipos(dados)
    if not any(t in TIPOS_LD for t in tipos):
        return None
    preco, nome = _preco(dados), _texto(dados.get("name"))
    if not preco or not nome:
        return None
    url = urljoin(url_pagina, str(dados.get("url") or url_pagina))
    endereco = dados.get("address") if isinstance(dados.get("address"), dict) else {}
    return Imovel(
        fonte=NOME,
        id=hashlib.sha1(f"{url}|{nome}".encode()).hexdigest()[:12],
        titulo=nome,
        preco=preco,
        url=url,
        tipo=_tipo(tipos, nome),
        cidade=str(endereco.get("addressLocality") or cidade_padrao),
        estado=str(endereco.get("addressRegion") or ""),
        bairro=str(endereco.get("addressNeighborhood") or ""),
        area=area_de(_valor(dados.get("floorSize"))),
        quartos=para_int(_valor(dados.get("numberOfBedrooms") or dados.get("numberOfRooms"))),
        banheiros=para_int(_valor(dados.get("numberOfBathroomsTotal") or dados.get("numberOfFullBathrooms"))),
        vendedor=vendedor,
        tipo_vendedor="imobiliaria",
        foto=_foto(dados),
    )


def extrair(html: str, url_pagina: str, cidade_padrao: str = CIDADE_PADRAO, vendedor: str = "") -> list[Imovel]:
    vendedor = vendedor or urlsplit(url_pagina).netloc.removeprefix("www.")
    imoveis = []
    for bloco in _LD_JSON.findall(html):
        try:
            dados = json.loads(bloco.strip())
        except json.JSONDecodeError:
            continue
        imoveis.extend(i for i in (converter(o, url_pagina, vendedor, cidade_padrao) for o in _objetos(dados)) if i)
    return list({i.chave: i for i in imoveis}.values())


def coletar(cliente, opcoes: dict, debug) -> list[Imovel]:
    resultado: list[Imovel] = []
    entradas = opcoes.get("urls") or []
    falhas = []
    for entrada in entradas:
        dados = entrada if isinstance(entrada, dict) else {"url": entrada}
        url = dados["url"]
        try:
            html = cliente.get(url)
        except Exception as erro:  # um site fora do ar não derruba os outros
            log.warning("Site %s ignorado: %s", url, erro)
            falhas.append(str(erro))
            continue
        debug(f"{NOME}-{urlsplit(url).netloc}.html", html)
        achados = extrair(html, url, dados.get("cidade", CIDADE_PADRAO), dados.get("vendedor", ""))
        if not achados:
            log.warning("Site %s não tem dados estruturados (JSON-LD) de imóveis", url)
        resultado.extend(achados)
    if entradas and len(falhas) == len(entradas):
        raise RuntimeError(f"nenhum site de imobiliária respondeu: {falhas[0]}")
    return resultado
