"""ZAP Imóveis e Viva Real: API JSON (glue-api) usada pelos próprios sites."""
from __future__ import annotations

import json
import logging
import re
from urllib.parse import urlencode, urljoin

from ..modelos import Imovel
from ..texto import area_de, para_int, slug, tipo_de, titulo_montado

log = logging.getLogger(__name__)
POR_PAGINA = 30
PORTAIS = {
    "zap": {
        "api": "https://glue-api.zapimoveis.com.br/v2/listings",
        "dominio": ".zapimoveis.com.br",
        "site": "https://www.zapimoveis.com.br",
    },
    "vivareal": {
        "api": "https://glue-api.vivareal.com/v2/listings",
        "dominio": ".vivareal.com.br",
        "site": "https://www.vivareal.com.br",
    },
}
# unitTypes da API -> tipo do site
CODIGOS_TIPO = {
    "HOME": "casa", "TWO_STORY_HOUSE": "casa", "CONDOMINIUM": "casa", "VILLAGE_HOUSE": "casa",
    "APARTMENT": "apartamento", "PENTHOUSE": "apartamento", "FLAT": "apartamento", "KITNET": "apartamento",
    "ALLOTMENT_LAND": "terreno", "RESIDENTIAL_ALLOTMENT_LAND": "terreno", "COMMERCIAL_ALLOTMENT_LAND": "terreno",
    "FARM": "rural", "COUNTRY_HOUSE": "rural",
    "COMMERCIAL_PROPERTY": "comercial", "OFFICE": "comercial", "BUSINESS": "comercial",
    "SHED_DEPOSIT_WAREHOUSE": "comercial", "COMMERCIAL_BUILDING": "comercial", "STORE": "comercial",
}
# A API devolve a URL da foto com marcadores que o site deles preenche. Marcador que sobrar
# na URL quebra a imagem (o card fica "Sem foto"), então todo marcador é trocado.
TAMANHO_FOTO = {"action": "fit-in", "width": "800", "height": "600"}
_MARCADOR = re.compile(r"\{(\w+)\}")


class RespostaInesperada(ValueError):
    pass


def _primeiro(valor):
    if isinstance(valor, list):
        return valor[0] if valor else None
    return valor


def url_api(portal: str, busca: dict, pagina: int, opcoes: dict) -> str:
    cidade, estado = busca["cidade"], busca.get("estado", "Minas Gerais")
    params = {
        "business": "SALE",
        "listingType": "USED",
        "categoryPage": "RESULT",
        "addressCity": cidade,
        "addressState": estado,
        "addressLocationId": f"BR>{estado}>NULL>{cidade}",
        "addressType": "city",
        "size": POR_PAGINA,
        "from": (pagina - 1) * POR_PAGINA,
    }
    opcoes = {**opcoes, **busca}  # a busca pode ter faixa de preço própria
    if opcoes.get("preco_max"):
        params["priceMax"] = opcoes["preco_max"]
    if opcoes.get("preco_min"):
        params["priceMin"] = opcoes["preco_min"]
    return f"{PORTAIS[portal]['api']}?{urlencode(params)}"


def cabecalhos(portal: str) -> dict:
    site = PORTAIS[portal]["site"]
    return {"x-domain": PORTAIS[portal]["dominio"], "Origin": site, "Referer": site + "/",
            "Accept": "application/json"}


def _foto(item: dict, listing: dict) -> str:
    valores = {**TAMANHO_FOTO, "description": slug(listing.get("title")) or "imovel"}
    for midia in item.get("medias") or listing.get("medias") or []:
        if isinstance(midia, dict) and midia.get("url") and midia.get("type", "IMAGE") == "IMAGE":
            return _MARCADOR.sub(lambda m: valores.get(m.group(1), "foto"), str(midia["url"]))
    return ""


def _preco_venda(listing: dict) -> dict:
    precos = [p for p in listing.get("pricingInfos") or [] if isinstance(p, dict)]
    return next((p for p in precos if p.get("businessType", "SALE") == "SALE"), {})


def converter(item: dict, portal: str) -> Imovel | None:
    listing = item.get("listing") or {}
    venda = _preco_venda(listing)
    preco = para_int(venda.get("price"))
    href = (item.get("link") or {}).get("href")
    if not listing.get("id") or not preco or not href:
        return None
    endereco = listing.get("address") or {}
    titulo = str(listing.get("title") or "")
    vendedor = str((item.get("account") or {}).get("name") or "")
    tipo = CODIGOS_TIPO.get(str(_primeiro(listing.get("unitTypes")) or "")) or tipo_de(titulo)
    bairro = str(endereco.get("neighborhood") or "")
    area = area_de(_primeiro(listing.get("usableAreas")) or _primeiro(listing.get("totalAreas")))
    quartos = para_int(_primeiro(listing.get("bedrooms")))
    return Imovel(
        fonte=portal,
        id=str(listing["id"]),
        titulo=titulo.strip() or titulo_montado(tipo, quartos, area, bairro),
        preco=preco,
        url=urljoin(PORTAIS[portal]["site"], str(href)),
        tipo=tipo,
        cidade=str(endereco.get("city") or ""),
        estado=str(endereco.get("stateAcronym") or ""),
        bairro=bairro,
        area=area,
        quartos=quartos,
        banheiros=para_int(_primeiro(listing.get("bathrooms"))),
        vagas=para_int(_primeiro(listing.get("parkingSpaces"))),
        condominio=para_int(venda.get("monthlyCondoFee")),
        iptu=para_int(venda.get("yearlyIptu")),
        vendedor=vendedor,
        tipo_vendedor="imobiliaria" if vendedor else "",
        foto=_foto(item, listing),
    )


def extrair(texto: str, portal: str) -> tuple[list[Imovel], int | None]:
    try:
        dados = json.loads(texto)
    except ValueError as erro:
        raise RespostaInesperada(f"{portal}: resposta não é JSON (bloqueio?)") from erro
    busca = (dados or {}).get("search") if isinstance(dados, dict) else None
    if not isinstance(busca, dict):
        raise RespostaInesperada(f"{portal}: JSON sem 'search' (API mudou?)")
    itens = (busca.get("result") or {}).get("listings") or []
    imoveis = [i for i in (converter(item, portal) for item in itens if isinstance(item, dict)) if i]
    return imoveis, para_int(busca.get("totalCount"))


def coletar(portal: str, cliente, opcoes: dict, debug) -> list[Imovel]:
    """Lê cada cidade de opcoes['buscas'] página a página, até acabar ou atingir 'paginas'."""
    resultado: list[Imovel] = []
    vistos: set[str] = set()
    falhas: list[Exception] = []
    for n, busca in enumerate(opcoes.get("buscas") or [], start=1):
        busca = busca if isinstance(busca, dict) else {"cidade": busca}
        for pagina in range(1, int(opcoes.get("paginas", 5)) + 1):
            try:
                texto = cliente.get(url_api(portal, busca, pagina, opcoes), **cabecalhos(portal))
                if pagina == 1:
                    debug(f"{portal}-b{n}-p1.json", texto)
                imoveis, total = extrair(texto, portal)
            except Exception as erro:  # bloqueio ou API mudou: segue para a próxima cidade
                falhas.append(erro)
                log.warning("%s busca %d parou na página %d (%s)", portal, n, pagina, erro)
                break
            novos = [i for i in imoveis if i.id not in vistos]
            vistos.update(i.id for i in novos)
            resultado.extend(novos)
            if not novos or (total is not None and pagina * POR_PAGINA >= total):
                break
    if not resultado and falhas:
        raise falhas[0]
    return resultado
