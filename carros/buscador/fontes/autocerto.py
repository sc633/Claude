"""Sites de revendas feitos na plataforma AutoCerto (ex.: lmveiculos.com.br).

A página /Veiculos lista o estoque inteiro em cartões "result-item" com
marca, modelo, versão, km, ano, preço e foto.
"""
from __future__ import annotations

import html as html_lib
import re
from urllib.parse import urljoin

from ..modelos import Anuncio
from ..texto import ano_de, normalizar, para_int

NOME = "lojas"
MARCADOR = "autocerto.com/"
PAGINA_ESTOQUE = "/Veiculos"
_CARTAO = re.compile(r'<div class="result-item">')
# Lojas com várias unidades põem a unidade antes (ex.: /setelagoas/Veiculo/...).
_LINK = re.compile(r'href="((?:/[\w-]+)?/Veiculo/[^"]+/(\d+)/detalhes)"')
_FOTO = re.compile(r'<img src="(https://[^"]+/fotos/[^"]+)"')
_MODELO = re.compile(r'class="vehicle-brand-model">([^<]+)<')
_MARCA = re.compile(r'class="vehicle-brand-name">([^<]+)<')
_VERSAO = re.compile(r'class="result-item-sub-title">([^<]+)<')
_PRECO = re.compile(r'class="price">(?:<small>[^<]*</small>)?\s*([\d.,]+)')
_SPEC = re.compile(r"<small>([^<]+)</small><strong>([^<]+)")
# Motos aparecem no mesmo estoque de algumas revendas.
_MOTO = re.compile(
    r"\b(cg|biz|titan|fan|bros|pop|xre|fazer|factor|nmax|pcx|lander|crosser|cb|cbr|xtz|ybr|twister"
    r"|adv|elite|sahara|hornet|africa twin|crf|nxr|tenere|xj6|mt ?\d+|ninja|z ?\d{3}|sbm"
    r"|[gfrs] ?\d{3,4} ?(gs|r|rs|rt|xr|adventure)?)\b"
)
# Marcas que só vendem motos.
_MARCA_MOTO = {"shineray", "yamaha", "kawasaki", "harley-davidson", "harley davidson", "triumph",
               "dafra", "haojue", "ducati", "royal enfield", "ktm", "mottu", "avelloz"}


def e_autocerto(html: str) -> bool:
    return MARCADOR in html


def _texto(regex: re.Pattern, bloco: str) -> str:
    achado = regex.search(bloco)
    return html_lib.unescape(achado.group(1)).strip() if achado else ""


def _e_moto(marca: str, modelo: str) -> bool:
    return normalizar(marca) in _MARCA_MOTO or bool(_MOTO.search(normalizar(modelo)))


def converter(bloco: str, url_base: str, vendedor: str, cidade: str) -> Anuncio | None:
    link = _LINK.search(bloco)
    preco = para_int(_texto(_PRECO, bloco))
    modelo, marca = _texto(_MODELO, bloco), _texto(_MARCA, bloco)
    if not link or not preco or not modelo or _e_moto(marca, modelo):
        return None
    specs = {normalizar(k): v for k, v in _SPEC.findall(bloco)}
    versao = _texto(_VERSAO, bloco)
    ano = ano_de(specs.get("ano"))
    titulo = " ".join(p for p in (marca.title(), modelo.title(), versao.title(), str(ano or "")) if p)
    return Anuncio(
        fonte=NOME,
        id=f"autocerto-{link.group(2)}",
        titulo=titulo,
        preco=preco,
        url=urljoin(url_base, link.group(1)),
        cidade=cidade,
        estado="MG",
        ano=ano,
        km=para_int(specs.get("km")) or None,  # "0 km" no site = não informado
        marca=marca.title(),
        modelo=modelo.title(),
        versao=versao.title(),
        vendedor=vendedor,
        tipo_vendedor="loja",
        foto=_texto(_FOTO, bloco),
    )


def extrair(html: str, url_base: str, vendedor: str, cidade: str = "Sete Lagoas") -> list[Anuncio]:
    blocos = _CARTAO.split(html)[1:]
    anuncios = [a for a in (converter(b, url_base, vendedor, cidade) for b in blocos) if a]
    return list({a.chave: a for a in anuncios}.values())
