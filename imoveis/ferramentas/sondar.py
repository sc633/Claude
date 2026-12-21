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


def _com_chave(no, chave: str):
    if isinstance(no, dict):
        if chave in no:
            yield no
        for v in no.values():
            yield from _com_chave(v, chave)
    elif isinstance(no, list):
        for v in no:
            yield from _com_chave(v, chave)


def imobzi(cliente, url: str) -> None:
    """Mostra os campos dos imóveis no bloco ng-state de um site Imobzi."""
    html = cliente.get(url)
    achado = re.search(r'<script[^>]*id="ng-state"[^>]*>(.*?)</script>', html, re.S)
    dados = json.loads(achado.group(1)) if achado else {}
    imoveis = list(_com_chave(dados, "sale_value"))
    print(f"## IMOBZI {url}: {len(imoveis)} com sale_value, {len({i.get('code') for i in imoveis})} códigos")
    for chave, valor in (imoveis[0] if imoveis else {}).items():
        print(f"   {chave} = {json.dumps(valor, ensure_ascii=False)[:160]}")
    totais = [(k, v) for k, v in _pares(dados) if re.search(r"total|count|page|cursor|next", k, re.I)]
    print(f"   paginação/totais: {totais[:10]}")


def _pares(no, prof=0):
    if prof > 6:
        return
    if isinstance(no, dict):
        for k, v in no.items():
            if not isinstance(v, (dict, list)):
                yield k, v
            yield from _pares(v, prof + 1)
    elif isinstance(no, list):
        for v in no[:3]:
            yield from _pares(v, prof + 1)


def main(urls: list[str]) -> None:
    cliente = Cliente(pausa_s=2)
    if urls and urls[0] == "--imobzi":
        for url in urls[1:]:
            imobzi(cliente, url)
        return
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
