"""Sites de lojas: lê dados estruturados schema.org (JSON-LD) dos anúncios."""
from __future__ import annotations

import hashlib
import json
import logging
import re
from urllib.parse import urljoin, urlsplit

from ..modelos import Anuncio
from . import autocerto, mobiauto
from ..texto import ano_de, para_int

NOME = "lojas"
log = logging.getLogger(__name__)
TIPOS_VEICULO = {"car", "vehicle", "product", "motorizedbicycle"}
_LD_JSON = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL | re.I
)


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


def _tipos(obj: dict) -> set[str]:
    tipo = obj.get("@type")
    tipos = tipo if isinstance(tipo, list) else [tipo]
    return {str(t).lower() for t in tipos if t}


def _texto(no) -> str:
    if isinstance(no, dict):
        return str(no.get("name") or "")
    return str(no or "")


def _preco(obj: dict) -> int | None:
    ofertas = obj.get("offers")
    if isinstance(ofertas, list):
        ofertas = ofertas[0] if ofertas else {}
    if isinstance(ofertas, dict):
        return para_int(ofertas.get("price") or ofertas.get("lowPrice"))
    return None


def _foto(obj: dict) -> str:
    imagem = obj.get("image")
    if isinstance(imagem, list):
        imagem = imagem[0] if imagem else ""
    if isinstance(imagem, dict):
        imagem = imagem.get("url") or imagem.get("contentUrl") or ""
    return str(imagem or "")


def converter(obj: dict, url_pagina: str, vendedor: str) -> Anuncio | None:
    if not (_tipos(obj) & TIPOS_VEICULO):
        return None
    preco = _preco(obj)
    nome = _texto(obj.get("name"))
    if not preco or not nome:
        return None
    url = urljoin(url_pagina, str(obj.get("url") or url_pagina))
    km = obj.get("mileageFromOdometer")
    km = km.get("value") if isinstance(km, dict) else km
    ano = ano_de(obj.get("vehicleModelDate") or obj.get("modelDate") or obj.get("productionDate") or nome)
    return Anuncio(
        fonte=NOME,
        id=hashlib.sha1(f"{url}|{nome}|{ano}".encode()).hexdigest()[:12],
        titulo=nome,
        preco=preco,
        url=url,
        ano=ano,
        km=para_int(km),
        marca=_texto(obj.get("brand") or obj.get("manufacturer")),
        modelo=_texto(obj.get("model")),
        vendedor=vendedor,
        tipo_vendedor="loja",
        foto=_foto(obj),
    )


def extrair(html: str, url_pagina: str, cidade_padrao: str = "", vendedor: str = "") -> list[Anuncio]:
    vendedor = vendedor or urlsplit(url_pagina).netloc.removeprefix("www.")
    anuncios = []
    for bloco in _LD_JSON.findall(html):
        try:
            dados = json.loads(bloco.strip())
        except json.JSONDecodeError:
            continue
        for obj in _objetos(dados):
            anuncio = converter(obj, url_pagina, vendedor)
            if anuncio:
                anuncios.append(anuncio.com(cidade=cidade_padrao) if cidade_padrao else anuncio)
    unicos = {a.chave: a for a in anuncios}
    return list(unicos.values())


def _estoque_autocerto(cliente, url: str, vendedor: str, cidade: str, debug) -> list[Anuncio]:
    # Lojas com várias unidades têm o estoque dentro da pasta (ex.: /setelagoas/Veiculos).
    base = url if url.endswith("/") else url + "/"
    candidatas = dict.fromkeys([urljoin(base, autocerto.PAGINA_ESTOQUE.lstrip("/")), urljoin(url, autocerto.PAGINA_ESTOQUE)])
    for estoque in candidatas:
        try:
            html = cliente.get(estoque)
        except Exception as erro:
            log.warning("Estoque %s ignorado: %s", estoque, erro)
            continue
        debug(f"{NOME}-{urlsplit(url).netloc}-estoque.html", html)
        return autocerto.extrair(html, estoque, vendedor, cidade)
    return []


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    resultado: list[Anuncio] = []
    # Perfil de loja na OLX fica de fora: responde 403, nunca trouxe anúncio e gasta a tolerância da OLX,
    # que só pode ser visitada uma vez por dia (fontes/olx.py já traz os anúncios dessas lojas).
    entradas = [e for e in (e if isinstance(e, dict) else {"url": e} for e in opcoes.get("urls") or [])
                if not urlsplit(e["url"]).netloc.endswith("olx.com.br")]
    falhas = []
    for dados in entradas:
        url = dados["url"]
        try:
            html = cliente.get(url)
        except Exception as erro:  # um site fora do ar não derruba os outros
            log.warning("Site %s ignorado: %s", url, erro)
            falhas.append(str(erro))
            continue
        debug(f"{NOME}-{urlsplit(url).netloc}.html", html)
        cidade, vendedor = dados.get("cidade", "Sete Lagoas"), dados.get("vendedor", "")
        achados = mobiauto.extrair(html, vendedor) if mobiauto.e_mobiauto(url) else extrair(html, url, cidade, vendedor)
        if not achados and autocerto.e_autocerto(html):
            achados = _estoque_autocerto(cliente, url, vendedor or urlsplit(url).netloc, cidade, debug)
        log.info("Site %s: %d anúncios com dados estruturados", url, len(achados))
        resultado.extend(achados)
    if entradas and len(falhas) == len(entradas):
        raise RuntimeError(f"nenhum site de loja respondeu: {falhas[0]}")
    return resultado
