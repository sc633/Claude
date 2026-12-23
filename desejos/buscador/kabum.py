"""Lê a busca pública da KaBuM (a mesma API que o site da loja usa)."""
from __future__ import annotations

import json
import re

from .buscape import Oferta
from .http import ErroHttp

API = "https://servicespub.prod.api.aws.grupokabum.com.br/catalog/v2/products"
SITE = "https://www.kabum.com.br/produto"
POR_PAGINA = 20


def url_busca(termos: str) -> str:
    from urllib.parse import urlencode

    return f"{API}?{urlencode({'query': termos, 'page_size': POR_PAGINA, 'page_number': 1})}"


def ler_resposta(texto: str) -> list[Oferta]:
    dados = json.loads(texto)
    ofertas = []
    for item in dados.get("data") or []:
        a = item.get("attributes") or {}
        if not a.get("available"):
            continue
        preco = a.get("price_with_discount") or a.get("price")
        slug = str(a.get("product_link") or "")
        if not preco or not item.get("id") or not re.fullmatch(r"[a-z0-9-]+", slug):
            continue
        fotos = [f for f in a.get("images") or [] if isinstance(f, str) and f.startswith("https://")]
        vendedor = ((a.get("marketplace") or {}).get("seller_name") or "").strip()
        ofertas.append(Oferta(
            nome=str(a.get("title") or "").strip(),
            preco=round(float(preco), 2),
            loja=f"KaBuM ({vendedor.title()})" if vendedor else "KaBuM",
            link=f"{SITE}/{int(item['id'])}/{slug}",
            foto=fotos[0] if fotos else "",
            fonte="kabum",
        ))
    return ofertas


def buscar(cliente, termos: str, debug=None) -> list[Oferta]:
    try:
        texto = cliente.get(url_busca(termos), Accept="application/json")
    except ErroHttp as erro:
        if "CATALOG_NOT_MATCH" in str(erro):  # a KaBuM responde 404 quando não acha nada
            return []
        raise
    if debug:
        debug(f"kabum_{re.sub(r'[^a-z0-9]+', '-', termos.lower())[:40]}.json", texto)
    return ler_resposta(texto)
