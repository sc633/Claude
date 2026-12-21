"""Sonda sites de imobiliárias: plataforma, JSON-LD e links de imóveis à venda.

Uso: python -m ferramentas.sondar URL [URL...]   (na pasta imoveis/)
Serve para decidir como ler um site novo antes de cadastrá-lo no config.yaml.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from urllib.parse import urljoin, urlsplit

from buscador.fontes.imobiliarias import _LD_JSON, _objetos, extrair
from buscador.http import Cliente

ASSINATURAS = {
    "kenlo/ingaia": r"kenlo|ingaia|vistasoft",
    "jetimob": r"jetimob",
    "imobzi": r"imobzi",
    "tecimob": r"tecimob",
    "univen": r"univen",
    "imoview": r"imoview",
    "wordpress": r"wp-content",
    "next.js": r"__NEXT_DATA__|self\.__next_f",
    "nuxt": r"__NUXT__",
    "imobibrasil": r"imobibrasil",
    "midas": r"midas",
}
_HREF = re.compile(r'href="([^"#]+)"', re.I)
_PRECO = re.compile(r"R\$\s*[0-9]{2,3}\.[0-9]{3}")
_IMOVEL = re.compile(r"(imove|imovel|venda|comprar|detalhe|propriedade)", re.I)


def _links(html: str, base: str) -> list[str]:
    host = urlsplit(base).netloc
    vistos = dict.fromkeys(urljoin(base, h) for h in _HREF.findall(html))
    return [u for u in vistos if urlsplit(u).netloc == host and _IMOVEL.search(urlsplit(u).path)]


def sondar(cliente, url: str) -> list[str]:
    try:
        html = cliente.get(url)
    except Exception as erro:
        print(f"## {url}\n   ERRO: {erro}")
        return []
    tipos = Counter()
    for bloco in _LD_JSON.findall(html):
        try:
            for obj in _objetos(json.loads(bloco.strip())):
                tipo = obj.get("@type")
                tipos.update(tipo if isinstance(tipo, list) else [str(tipo)])
        except ValueError:
            tipos["(json inválido)"] += 1
    plataforma = [n for n, p in ASSINATURAS.items() if re.search(p, html, re.I)]
    gerador = re.search(r'<meta[^>]+name="generator"[^>]+content="([^"]+)"', html, re.I)
    links = _links(html, url)
    print(f"## {url}\n   {len(html)} bytes | plataforma: {plataforma} | generator: {gerador.group(1) if gerador else '-'}")
    print(f"   JSON-LD: {dict(tipos)} | imóveis lidos pelo leitor atual: {len(extrair(html, url))}")
    print(f"   preços no HTML: {len(_PRECO.findall(html))}")
    for link in links[:12]:
        print(f"   link: {link}")
    return links


def bruto(cliente, url: str) -> None:
    """Mostra os dados estruturados, a paginação e um trecho em volta do 1º preço."""
    try:
        html = cliente.get(url)
    except Exception as erro:
        print(f"## BRUTO {url}\n   ERRO: {erro}")
        return
    print(f"## BRUTO {url} ({len(html)} bytes)")
    for n, bloco in enumerate(_LD_JSON.findall(html)[:4]):
        print(f"   LD{n}: {' '.join(bloco.split())[:3000]}")
    scripts = re.findall(r'<script([^>]*type="application/json"[^>]*)>', html, re.I)
    print(f"   scripts JSON: {scripts[:5]} | sale_value: {html.count('sale_value')}")
    detalhes = {h for h in _HREF.findall(html) if re.search(r"/imovel/\\d+/|detalhes-imovel/|/imovel/[a-z0-9-]+-code-\\d+", h)}
    print(f"   links de imóvel: {len(detalhes)} ex.: {sorted(detalhes)[:3]}")
    pags = sorted({h for h in _HREF.findall(html) if re.search(r"pag|page|pg=|/p/", h, re.I)})
    print(f"   paginação: {pags[:8]}")
    preco = _PRECO.search(html)
    if preco:
        trecho = " ".join(html[max(0, preco.start() - 1500): preco.end() + 500].split())
        print(f"   TRECHO: {trecho}")


def main(urls: list[str]) -> None:
    cliente = Cliente(pausa_s=2)
    if urls and urls[0] == "--bruto":
        for url in urls[1:]:
            bruto(cliente, url)
        return
    for url in urls:
        links = sondar(cliente, url)
        venda = [l for l in links if re.search(r"venda|comprar", l, re.I)]
        if venda:  # um nível abaixo: a página de listagem de venda
            sondar(cliente, venda[0])


if __name__ == "__main__":
    main(sys.argv[1:])
