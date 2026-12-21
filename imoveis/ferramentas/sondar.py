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
    print(f"   preços no HTML: {len(re.findall(r'R\\$ ?[0-9]{2,3}[.][0-9]{3}', html))}")
    for link in links[:12]:
        print(f"   link: {link}")
    return links


def main(urls: list[str]) -> None:
    cliente = Cliente(pausa_s=2)
    for url in urls:
        links = sondar(cliente, url)
        venda = [l for l in links if re.search(r"venda|comprar", l, re.I)]
        if venda:  # um nível abaixo: a página de listagem de venda
            sondar(cliente, venda[0])


if __name__ == "__main__":
    main(sys.argv[1:])
