"""Imobzi (Maria José): a página de listagem traz os imóveis no bloco JSON `ng-state` do Angular."""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin

from ...modelos import Imovel
from ...texto import area_de, para_int, tipo_de
from . import prefixo_id

FONTE = "imobiliarias"
_ESTADO = re.compile(r'<script[^>]*id="ng-state"[^>]*>(.*?)</script>', re.DOTALL)


class PaginaInesperada(ValueError):
    pass


def _com_preco(no):
    """Todos os dicts com 'sale_value' e 'code', em qualquer profundidade."""
    if isinstance(no, dict):
        if "sale_value" in no and no.get("code"):
            yield no
        for filho in no.values():
            yield from _com_preco(filho)
    elif isinstance(no, list):
        for filho in no:
            yield from _com_preco(filho)


def converter(item: dict, base: str, vendedor: str, cidade_padrao: str) -> Imovel | None:
    preco = para_int(item.get("sale_value"))
    if not preco or item.get("site_publish_sale_price") is False or not item.get("site_url"):
        return None
    titulo = " ".join(str(item.get("site_title") or "").split())
    foto = item.get("cover_photo") if isinstance(item.get("cover_photo"), dict) else {}
    return Imovel(
        fonte=FONTE,
        id=f"{prefixo_id(base)}-{item['code']}",
        titulo=titulo,
        preco=preco,
        url=urljoin(base, str(item["site_url"])),
        tipo=tipo_de(item.get("property_type"), titulo),
        cidade=str(item.get("city") or cidade_padrao),
        estado=str(item.get("state") or ""),
        bairro=str(item.get("neighborhood") or ""),
        area=area_de(item.get("useful_area") or item.get("area") or item.get("lot_area")),
        quartos=para_int(item.get("bedroom")),
        banheiros=para_int(item.get("bathroom")),
        vagas=para_int(item.get("garage")),
        vendedor=vendedor,
        tipo_vendedor="imobiliaria",
        foto=str(foto.get("url") or ""),
    )


def extrair(html: str, base: str, vendedor: str, cidade_padrao: str) -> list[Imovel]:
    achado = _ESTADO.search(html)
    if not achado:
        raise PaginaInesperada(f"{base}: bloco ng-state não encontrado (layout novo?)")
    por_codigo: dict[str, Imovel] = {}
    for item in _com_preco(json.loads(achado.group(1))):
        imovel = converter(item, base, vendedor, cidade_padrao)
        if imovel and imovel.id not in por_codigo:  # o 1º é o da lista completa; o do banner é resumido
            por_codigo[imovel.id] = imovel
    return list(por_codigo.values())


def coletar(cliente, entrada: dict, debug) -> list[Imovel]:
    html = cliente.get(entrada["url"])
    debug(f"imobzi-{prefixo_id(entrada['url'])}.html", html)
    return extrair(html, entrada["url"], entrada.get("vendedor") or prefixo_id(entrada["url"]),
                   entrada.get("cidade", "Sete Lagoas"))
