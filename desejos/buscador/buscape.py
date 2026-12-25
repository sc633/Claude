"""Lê a página de busca do Buscapé (ou do Zoom, que usa o mesmo layout).

Cada resultado vem como um cartão HTML com data-testid="product-card::...".
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from urllib.parse import quote_plus

from .http import ErroHttp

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


def url_busca(termos: str, fonte: str = "buscape", pagina: int = 1) -> str:
    extra = f"&page={pagina}" if pagina > 1 else ""
    return f"{SITES[fonte]}/search?q={quote_plus(termos)}{extra}"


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


def buscar(cliente, termos: str, fonte: str = "buscape", debug=None, pagina: int = 1) -> list[Oferta]:
    html_pagina = cliente.get(url_busca(termos, fonte, pagina))
    if debug:
        debug(f"{fonte}_{re.sub(r'[^a-z0-9]+', '-', termos.lower())[:40]}_p{pagina}.html", html_pagina)
    return ler_pagina(html_pagina, fonte)


_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
PAGINAS = 2
GRUPOS_ABERTOS = 3


def e_grupo(oferta: Oferta) -> bool:
    """Cartão que junta várias lojas ("3 lojas", "Várias lojas"): abre a página do produto."""
    return oferta.loja.endswith("lojas") and "/lead?" not in oferta.link


def ler_produto(pagina: str, fonte: str = "buscape") -> list[Oferta]:
    """Cada loja da página "Compare preços em N lojas", com o nome real da loja."""
    achado = _NEXT_DATA.search(pagina)
    if not achado:
        return []
    try:
        dados = json.loads(achado.group(1))
        lista = dados["props"]["initialReduxState"]["offers"]["offerList"]
    except (ValueError, KeyError, TypeError):
        return []
    ofertas = []
    for item in lista or []:
        oid, preco, loja = str(item.get("id") or ""), item.get("price"), str(item.get("sellerName") or "").strip()
        if not oid.isdigit() or not preco or not loja:
            continue
        foto = str(item.get("imageUrl") or "")
        ofertas.append(Oferta(
            nome=" ".join(str(item.get("name") or "").split()),
            preco=round(float(preco), 2),
            loja=loja,
            link=f"{SITES[fonte]}/lead?oid={oid}&channel=86",
            foto=foto if foto.startswith("https://") else "",
            fonte=fonte,
        ))
    return ofertas


def buscar_tudo(cliente, termos: str, fonte: str = "buscape", debug=None) -> list[Oferta]:
    """Duas páginas de resultados e as lojas de até 3 cartões agrupados.

    A primeira página é obrigatória (se falhar, a fonte falhou); o resto é extra.
    """
    ofertas = buscar(cliente, termos, fonte, debug)
    for pagina in range(2, PAGINAS + 1):
        try:
            ofertas += buscar(cliente, termos, fonte, debug, pagina)
        except ErroHttp:
            break
    grupos = [o for o in ofertas if e_grupo(o)][:GRUPOS_ABERTOS]
    for grupo in grupos:
        try:
            lojas = ler_produto(cliente.get(grupo.link), fonte)
        except ErroHttp:
            continue
        if lojas:
            ofertas = [o for o in ofertas if o is not grupo] + lojas
    return ofertas
