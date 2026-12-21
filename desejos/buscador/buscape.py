"""Lê a página de busca do Buscapé (ou do Zoom, que usa o mesmo layout).

Cada resultado vem como um cartão HTML com data-testid="product-card::...".
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass
from urllib.parse import quote_plus

SITES = {
    "buscape": "https://www.buscape.com.br",
    "zoom": "https://www.zoom.com.br",
}

_CARTAO = 'data-testid="product-card"'
_HREF = re.compile(r'href="([^"]+)"')
_NOME = re.compile(r'::name"[^>]*>(.*?)</h2>', re.S)
_PRECO = re.compile(r'::price"[^>]*>(.*?)</div>', re.S)
_FOTO = re.compile(r'::image".*?<img[^>]*?\ssrc="([^"]+)"', re.S)
_LOJA = re.compile(r'data-area="merchant"><span[^>]*>(.*?)</span>', re.S)
_COMPARE = re.compile(r"Compare em (\d+) lojas?")
_VALOR = re.compile(r"R\$\s*([\d.]+,\d{2})")
_TAG = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class Oferta:
    nome: str
    preco: float
    loja: str
    link: str
    foto: str
    fonte: str

    def para_dict(self) -> dict:
        return {"nome": self.nome, "preco": self.preco, "loja": self.loja,
                "link": self.link, "foto": self.foto, "fonte": self.fonte}


def url_busca(termos: str, fonte: str = "buscape") -> str:
    return f"{SITES[fonte]}/search?q={quote_plus(termos)}"


def preco_de(texto: str) -> float | None:
    achado = _VALOR.search(texto)
    if not achado:
        return None
    return float(achado.group(1).replace(".", "").replace(",", "."))


def _texto(trecho: str) -> str:
    return " ".join(html.unescape(_TAG.sub(" ", trecho)).split())


def _absoluto(link: str, fonte: str) -> str:
    link = html.unescape(link)
    if link.startswith("/"):
        return SITES[fonte] + link
    return link if link.startswith("https://") else ""


def ler_cartao(cartao: str, fonte: str) -> Oferta | None:
    nome = _NOME.search(cartao)
    preco = _PRECO.search(cartao)
    href = _HREF.search(cartao)
    if not (nome and preco and href):
        return None
    valor = preco_de(_texto(preco.group(1)))
    link = _absoluto(href.group(1), fonte)
    if valor is None or not link:
        return None
    foto = _FOTO.search(cartao)
    foto_url = html.unescape(foto.group(1)) if foto else ""
    loja = _LOJA.search(cartao)
    compare = _COMPARE.search(cartao)
    if loja:
        nome_loja = _texto(loja.group(1))
    elif compare:
        nome_loja = f"{compare.group(1)} lojas"
    else:
        nome_loja = "Várias lojas"
    return Oferta(
        nome=_texto(nome.group(1)),
        preco=valor,
        loja=nome_loja,
        link=link,
        foto=foto_url if foto_url.startswith("https://") else "",
        fonte=fonte,
    )


def ler_pagina(pagina: str, fonte: str = "buscape") -> list[Oferta]:
    ofertas = []
    for cartao in pagina.split(_CARTAO)[1:]:
        oferta = ler_cartao(cartao, fonte)
        if oferta:
            ofertas.append(oferta)
    return ofertas


def buscar(cliente, termos: str, fonte: str = "buscape", debug=None) -> list[Oferta]:
    pagina = cliente.get(url_busca(termos, fonte))
    if debug:
        debug(f"{fonte}_{re.sub(r'[^a-z0-9]+', '-', termos.lower())[:40]}.html", pagina)
    return ler_pagina(pagina, fonte)
