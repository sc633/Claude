"""Webmotors: usa a API JSON que o próprio site consome."""
from __future__ import annotations

import json
import logging
from urllib.parse import quote

from ..modelos import Anuncio
from ..texto import ano_de, para_int, slug

NOME = "webmotors"
log = logging.getLogger(__name__)
API = (
    "https://www.webmotors.com.br/api/search/car?url={url}"
    "&actualPage={pagina}&displayPerPage=24&order=1&showMenu=false"
    "&showCount=true&showBreadCrumb=false&testAB=false&returnUrl=false"
)
BASE = "https://www.webmotors.com.br"


def url_api(url_busca: str, pagina: int) -> str:
    return API.format(url=quote(url_busca, safe=""), pagina=pagina)


def _valor(no) -> str:
    if isinstance(no, dict):
        return str(no.get("Value") or "")
    return str(no or "")


def _url_anuncio(item: dict, spec: dict, ano_fab, ano_mod) -> str:
    partes = [
        slug(_valor(spec.get("Make"))),
        slug(_valor(spec.get("Model"))),
        slug(_valor(spec.get("Version"))),
        f"{para_int(spec.get('NumberPorts')) or 4}-portas",
        f"{ano_fab or ano_mod}-{ano_mod or ano_fab}",
        str(item.get("UniqueId")),
    ]
    return f"{BASE}/comprar/" + "/".join(p for p in partes if p)


def _estado(texto: str) -> str:
    # "Minas Gerais (MG)" -> "MG"
    if "(" in texto and texto.endswith(")"):
        return texto[texto.rfind("(") + 1 : -1]
    return texto


def converter(item: dict) -> Anuncio | None:
    spec = item.get("Specification") or {}
    preco = para_int((item.get("Prices") or {}).get("Price"))
    if not item.get("UniqueId") or not preco:
        return None
    vendedor = item.get("Seller") or {}
    ano_fab = ano_de(spec.get("YearFabrication"))
    ano_mod = ano_de(spec.get("YearModel"))
    fotos = (item.get("Media") or {}).get("Photos") or []
    foto = (fotos[0].get("PhotoPath") or "").replace("\\", "/") if fotos else ""
    if foto and not foto.startswith("http"):
        foto = "https://image.webmotors.com.br/_fotos/anunciousados/gigante/" + foto.lstrip("/")
    marca, modelo, versao = (_valor(spec.get(k)) for k in ("Make", "Model", "Version"))
    return Anuncio(
        fonte=NOME,
        id=str(item["UniqueId"]),
        titulo=spec.get("Title") or " ".join(p for p in (marca, modelo, versao) if p),
        preco=preco,
        url=_url_anuncio(item, spec, ano_fab, ano_mod),
        cidade=str(vendedor.get("City") or ""),
        estado=_estado(str(vendedor.get("State") or "")),
        ano=ano_mod or ano_fab,
        km=para_int(spec.get("Odometer")),
        marca=marca,
        modelo=modelo,
        versao=versao,
        vendedor=str(vendedor.get("FantasyName") or ""),
        tipo_vendedor="loja" if vendedor.get("SellerType") == "PJ" else "particular",
        foto=foto,
    )


def extrair(texto_json: str) -> tuple[list[Anuncio], int | None]:
    """Retorna (anúncios, total informado pela API)."""
    dados = json.loads(texto_json)
    itens = dados.get("SearchResults") or []
    anuncios = [a for a in (converter(i) for i in itens) if a]
    return anuncios, para_int(dados.get("Count"))


POR_PAGINA = 24


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    """Erro numa página encerra só aquela busca; as páginas anteriores ficam."""
    resultado: list[Anuncio] = []
    falhas: list[Exception] = []
    for n, url_busca in enumerate(opcoes.get("urls") or [], start=1):
        for pagina in range(1, int(opcoes.get("paginas", 5)) + 1):
            try:
                texto = cliente.get(url_api(url_busca, pagina), Referer=url_busca)
                if pagina == 1:
                    debug(f"{NOME}-u{n}-p1.json", texto)
                anuncios, total = extrair(texto)
            except Exception as erro:
                falhas.append(erro)
                log.warning("Webmotors URL %d parou na página %d (%s)", n, pagina, erro)
                break
            resultado.extend(anuncios)
            if not anuncios or (total is not None and pagina * POR_PAGINA >= total):
                break
    if not resultado and falhas:
        raise falhas[0]
    return resultado
