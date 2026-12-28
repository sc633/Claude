"""Sites de imobiliárias. Cada site do config diz a plataforma ("plataforma"):

- jsonld (padrão): a página tem os imóveis em dados estruturados schema.org;
- detalhes: a página só lista links; os dados ficam em JSON-LD na página de cada imóvel;
- imobibrasil, imobzi, imoview e loft: leitores próprios dessas plataformas (fontes/plataformas/).
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

from ..modelos import Imovel
from ..texto import area_de, para_int, tipo_de
from .plataformas import bairro_do_texto, imobibrasil, imobzi, imoview, loft

NOME = "imobiliarias"
log = logging.getLogger(__name__)
CIDADE_PADRAO = "Sete Lagoas"
MAX_DETALHES = 30  # páginas de imóvel abertas por listagem no modo "detalhes" (cada uma é uma requisição)
SITES_AO_MESMO_TEMPO = 6
_HREF = re.compile(r'href="([^"#]+)"', re.I)
TIPOS_LD = {
    "house": "casa", "singlefamilyresidence": "casa",
    "apartment": "apartamento", "apartmentcomplex": "apartamento",
    "land": "terreno",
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
    # Alguns sites perdem o travessão na codificação e mandam "Venda de casa ? Sete Lagoas".
    preco, nome = _preco(dados), " ".join(re.sub(r"\s\?\s", " - ", _texto(dados.get("name"))).split())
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
        bairro=str(endereco.get("addressNeighborhood") or bairro_do_texto(nome)),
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


def _jsonld(cliente, entrada: dict, debug) -> list[Imovel]:
    url = entrada["url"]
    html = cliente.get(url)
    debug(f"{NOME}-{urlsplit(url).netloc}.html", html)
    return extrair(html, url, entrada.get("cidade", CIDADE_PADRAO), entrada.get("vendedor", ""))


def _detalhes(cliente, entrada: dict, debug) -> list[Imovel]:
    """Abre a listagem, pega os links de imóvel (padrão em "detalhes") e lê o JSON-LD de cada um."""
    url = entrada["url"]
    html = cliente.get(url)
    debug(f"{NOME}-{urlsplit(url).netloc}-lista.html", html)
    padrao = re.compile(entrada["detalhes"])
    links = list(dict.fromkeys(urljoin(url, h) for h in _HREF.findall(html) if padrao.search(h)))
    resultado = []
    for link in links[: int(entrada.get("max_detalhes") or MAX_DETALHES)]:
        try:
            resultado.extend(extrair(cliente.get(link), link, entrada.get("cidade", CIDADE_PADRAO),
                                     entrada.get("vendedor", "")))
        except Exception as erro:  # um imóvel fora do ar não derruba a listagem
            log.warning("Imóvel %s ignorado: %s", link, erro)
    return resultado


LEITORES = {
    "jsonld": _jsonld,
    "detalhes": _detalhes,
    "imobibrasil": imobibrasil.coletar,
    "imobzi": imobzi.coletar,
    "imoview": imoview.coletar,
    "loft": loft.coletar,
}


def _ler_site(cliente, dados: dict, debug) -> tuple[list[Imovel], str]:
    """Imóveis de um site e o erro dele, se houve: um site fora do ar não derruba os outros."""
    url, plataforma = dados["url"], dados.get("plataforma", "jsonld")
    try:
        leitor = LEITORES.get(plataforma)
        if not leitor:
            raise ValueError(f"plataforma desconhecida {plataforma!r}; use {', '.join(LEITORES)}")
        achados = leitor(cliente, dados, debug)
    except Exception as erro:
        log.warning("Site %s ignorado: %s", url, erro)
        return [], str(erro)
    log.info("Site %s (%s): %d imóveis", url, plataforma, len(achados))
    if not achados:
        log.warning("Site %s não trouxe nenhum imóvel: confira a URL ou a plataforma", url)
    return achados, ""


def coletar(cliente, opcoes: dict, debug) -> list[Imovel]:
    """Lê sites diferentes ao mesmo tempo; as páginas de um mesmo site vão em fila, com a pausa de sempre."""
    entradas = [e if isinstance(e, dict) else {"url": e} for e in opcoes.get("urls") or []]
    por_site: dict[str, list[int]] = {}
    for posicao, dados in enumerate(entradas):
        por_site.setdefault(urlsplit(dados["url"]).netloc, []).append(posicao)

    def ler_fila(posicoes: list[int]) -> list[tuple[int, tuple[list[Imovel], str]]]:
        return [(p, _ler_site(cliente, entradas[p], debug)) for p in posicoes]

    with ThreadPoolExecutor(SITES_AO_MESMO_TEMPO) as executor:
        lidos = dict(par for fila in executor.map(ler_fila, por_site.values()) for par in fila)
    falhas = [lidos[p][1] for p in range(len(entradas)) if lidos[p][1]]
    if entradas and len(falhas) == len(entradas):
        raise RuntimeError(f"nenhum site de imobiliária respondeu: {falhas[0]}")
    return [imovel for p in range(len(entradas)) for imovel in lidos[p][0]]
