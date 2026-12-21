"""ImobiBrasil (Lago, Inovae, Wanderlei Mendes, Recanto): a listagem traz um BuyAction por imóvel.

Cada página (`/imovel/venda/?pag=N`) tem 15 imóveis em JSON-LD com preço, endereço, foto e um nome
padronizado: "Casa para Venda, em Sete Lagoas, bairro INTERLAGOS, 1 dormitório, 1 banheiro, 4 vagas".
"""
from __future__ import annotations

import json
import logging
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ...modelos import Imovel
from ...texto import area_de, para_int, tipo_de, titulo_montado
from . import bairro_do_texto, prefixo_id

log = logging.getLogger(__name__)
FONTE = "imobiliarias"
PAGINAS_PADRAO = 10
_LD_JSON = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL | re.I)
_ID = re.compile(r"/imovel/(\d+)/")
_AREA_UTIL = re.compile(r"área (?:construída|útil|privativa)\s+([\d.,]+)\s*m", re.I)
_AREA_TOTAL = re.compile(r"área total\s+([\d.,]+)\s*m", re.I)


def _numero(padrao: str, texto: str) -> int | None:
    achado = re.search(padrao, texto, re.I)
    return int(achado.group(1)) if achado else None


def _acoes(html: str):
    for bloco in _LD_JSON.findall(html):
        try:
            dados = json.loads(bloco)
        except ValueError:
            continue
        for obj in dados if isinstance(dados, list) else [dados]:
            if isinstance(obj, dict) and obj.get("@type") == "BuyAction" and isinstance(obj.get("object"), dict):
                yield obj


def converter(acao: dict, vendedor: str, cidade_padrao: str) -> Imovel | None:
    lugar = acao["object"]
    nome, url = str(lugar.get("name") or ""), str(lugar.get("url") or "")
    preco, codigo = para_int(acao.get("price")), _ID.search(url)
    if not preco or not codigo or not nome:
        return None
    area_texto = _AREA_UTIL.search(nome) or _AREA_TOTAL.search(nome)
    tipo, bairro = tipo_de(nome), bairro_do_texto(nome)
    quartos, area = _numero(r"(\d+)\s+dormit", nome), area_de(area_texto.group(1)) if area_texto else None
    endereco = lugar.get("address") if isinstance(lugar.get("address"), dict) else {}
    return Imovel(
        fonte=FONTE,
        id=f"{prefixo_id(url)}-{codigo.group(1)}",
        titulo=titulo_montado(tipo, quartos, area, bairro),
        preco=preco,
        url=url,
        tipo=tipo,
        cidade=str(endereco.get("addressLocality") or cidade_padrao),
        estado=str(endereco.get("addressRegion") or "MG"),
        bairro=bairro,
        area=area,
        quartos=quartos,
        banheiros=_numero(r"(\d+)\s+banheiro", nome),
        vagas=_numero(r"(\d+)\s+vaga", nome),
        vendedor=vendedor,
        tipo_vendedor="imobiliaria",
        foto=str(lugar.get("image") or ""),
    )


def extrair(html: str, vendedor: str, cidade_padrao: str) -> list[Imovel]:
    return [i for i in (converter(a, vendedor, cidade_padrao) for a in _acoes(html)) if i]


def url_pagina(url: str, pagina: int) -> str:
    partes = urlsplit(url)
    params = [(k, v) for k, v in parse_qsl(partes.query) if k != "pag"] + [("pag", str(pagina))]
    return urlunsplit(partes._replace(query=urlencode(params)))


def coletar(cliente, entrada: dict, debug) -> list[Imovel]:
    """Lê as páginas da listagem até uma vir vazia ou repetida."""
    vendedor, cidade = entrada.get("vendedor") or prefixo_id(entrada["url"]), entrada.get("cidade", "Sete Lagoas")
    resultado: list[Imovel] = []
    vistos: set[str] = set()
    for pagina in range(1, int(entrada.get("paginas") or PAGINAS_PADRAO) + 1):
        html = cliente.get(url_pagina(entrada["url"], pagina))
        if pagina == 1:
            debug(f"imobibrasil-{prefixo_id(entrada['url'])}.html", html)
        novos = [i for i in extrair(html, vendedor, cidade) if i.id not in vistos]
        if not novos:
            break
        vistos.update(i.id for i in novos)
        resultado.extend(novos)
    return resultado
