"""OLX Imóveis: lê os dados dos anúncios embutidos na página de busca (Next.js)."""
from __future__ import annotations

import json
import logging
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..http import ErroHttp
from ..modelos import Imovel
from ..texto import area_de, normalizar, para_int, tipo_de

NOME = "olx"
log = logging.getLogger(__name__)
_NEXT_DATA = re.compile(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)
# Next.js App Router: os dados vêm em pedaços self.__next_f.push([1,"..."])
_NEXT_F = re.compile(r'self\.__next_f\.push\(\[\d+,\s*("(?:[^"\\]|\\.)*")\]\)', re.DOTALL)
_ADS = re.compile(r'"ads":\s*\[')
# Nome da propriedade na OLX -> aliases (nome técnico ou rótulo exibido).
_PROPRIEDADES = {
    "area": ("size", "area_util", "area util", "area construida", "area"),
    "quartos": ("rooms", "quartos"),
    "banheiros": ("bathrooms", "banheiros"),
    "vagas": ("garage_spaces", "vagas na garagem", "vagas"),
    "condominio": ("condominio", "condominium"),
    "iptu": ("iptu",),
    "categoria": ("category", "categoria"),
    "subtipo": ("real_estate_type", "tipo"),
}


class PaginaInesperada(ValueError):
    pass


# A OLX responde 403 quando barra o robô: para na hora, sem insistir nem tentar outra página.
BLOQUEIO = frozenset({403, 429})


def url_pagina(url_busca: str, pagina: int) -> str:
    partes = urlsplit(url_busca)
    params = [(k, v) for k, v in parse_qsl(partes.query) if k != "o"]
    if pagina > 1:
        params.append(("o", str(pagina)))
    return urlunsplit(partes._replace(query=urlencode(params)))


def com_faixa_de_preco(url_busca: str, preco_min: int | None, preco_max: int | None) -> str:
    """Põe o preço mínimo (ps) e máximo (pe) da busca na URL, se ela ainda não tiver.

    Sem isso a OLX devolve imóveis de qualquer preço e as páginas acabam antes dos que cabem
    no orçamento; menos páginas também quer dizer menos chance de bloqueio.
    """
    partes = urlsplit(url_busca)
    params = parse_qsl(partes.query)
    nomes = {k for k, _ in params}
    for nome, valor in (("ps", preco_min), ("pe", preco_max)):
        if valor and nome not in nomes:
            params.append((nome, str(valor)))
    return urlunsplit(partes._replace(query=urlencode(params)))


def _buscar_lista_anuncios(no):
    """Procura recursivamente uma lista de dicts com 'listId' e 'subject'."""
    if isinstance(no, list):
        if any(isinstance(i, dict) and "listId" in i and "subject" in i for i in no):
            return no
        filhos = no
    elif isinstance(no, dict):
        filhos = no.values()
    else:
        return None
    for filho in filhos:
        achado = _buscar_lista_anuncios(filho)
        if achado is not None:
            return achado
    return None


def _propriedades(ad: dict) -> dict:
    """Junta as propriedades do anúncio pelo nome técnico e pelo rótulo."""
    brutas = {}
    for p in ad.get("properties") or []:
        if isinstance(p, dict):
            for chave in (p.get("name"), p.get("label")):
                if chave:
                    brutas[normalizar(str(chave))] = p.get("value")
    return {
        campo: next((brutas[a] for a in aliases if brutas.get(a) not in (None, "")), None)
        for campo, aliases in _PROPRIEDADES.items()
    }


def _local(ad: dict) -> tuple[str, str, str]:
    det = ad.get("locationDetails") or {}
    bairro = str(det.get("neighbourhood") or det.get("neighborhood") or "")
    if det.get("municipality"):
        return str(det["municipality"]), str(det.get("uf") or ""), bairro
    texto = str(ad.get("location") or "")
    partes = [p.strip() for p in re.split(r"[,\-]", texto) if p.strip()]
    if len(partes) >= 2 and len(partes[-1]) == 2:
        return partes[-2], partes[-1], bairro or (partes[-3] if len(partes) >= 3 else "")
    return (partes[0] if partes else ""), "", bairro


def _tipo(props: dict, ad: dict, titulo: str) -> str:
    categoria = str(ad.get("category") or props.get("categoria") or "")
    if "sitio" in normalizar(categoria):  # "Terrenos, sítios e fazendas": o título decide
        tipo = tipo_de(props.get("subtipo"), titulo)
        return tipo if tipo in ("terreno", "rural") else "terreno"
    return tipo_de(props.get("subtipo"), categoria, titulo)


def converter(ad: dict) -> Imovel | None:
    preco = para_int(ad.get("price") or ad.get("priceValue"))
    if not ad.get("listId") or not preco or not ad.get("url"):
        return None
    props = _propriedades(ad)
    cidade, estado, bairro = _local(ad)
    titulo = str(ad.get("subject") or ad.get("title") or "")
    imagens = ad.get("images") or []
    foto = (imagens[0].get("original") if imagens and isinstance(imagens[0], dict) else "") or ad.get("thumbnail") or ""
    return Imovel(
        fonte=NOME,
        id=str(ad["listId"]),
        titulo=titulo,
        preco=preco,
        url=str(ad["url"]),
        tipo=_tipo(props, ad, titulo),
        cidade=cidade,
        estado=estado,
        bairro=bairro,
        area=area_de(props["area"]),
        quartos=para_int(props["quartos"]),
        banheiros=para_int(props["banheiros"]),
        vagas=para_int(props["vagas"]),
        condominio=para_int(props["condominio"]),
        iptu=para_int(props["iptu"]),
        tipo_vendedor="imobiliaria" if ad.get("professionalAd") else "particular",
        foto=str(foto),
    )


def _listas_rsc(html: str) -> list:
    """Decodifica o payload RSC e devolve as listas que seguem cada '"ads":['."""
    payload = "".join(json.loads(pedaco) for pedaco in _NEXT_F.findall(html))
    decodificador = json.JSONDecoder()
    listas = []
    for achado in _ADS.finditer(payload):
        try:
            lista, _ = decodificador.raw_decode(payload, achado.end() - 1)
        except ValueError:
            continue
        listas.append(lista)
    return listas


def anuncios_brutos(html: str) -> list[dict]:
    achado = _NEXT_DATA.search(html)
    if achado:
        lista = _buscar_lista_anuncios(json.loads(achado.group(1))) or []
    else:
        listas = _listas_rsc(html)
        if not listas:
            raise PaginaInesperada("OLX: dados dos anúncios não encontrados (bloqueio ou layout novo)")
        lista = [ad for sub in listas if isinstance(sub, list) for ad in sub]
    return [ad for ad in lista if isinstance(ad, dict)]


def extrair(html: str) -> list[Imovel]:
    return [i for i in (converter(ad) for ad in anuncios_brutos(html)) if i]


def coletar(cliente, opcoes: dict, debug) -> list[Imovel]:
    """Lê cada URL página a página. Se a OLX barrar o robô, para tudo e fica com o que já veio.

    Quando os anúncios da cidade acabam, a OLX completa com outras cidades: página sem nenhum
    anúncio das cidades da busca encerra a URL.
    """
    resultado: list[Imovel] = []
    vistos: set[str] = set()
    cidades = set(opcoes.get("cidades") or ())
    falhas: list[Exception] = []
    for n, entrada in enumerate(opcoes.get("urls") or [], start=1):
        dados = {**opcoes, **(entrada if isinstance(entrada, dict) else {"url": entrada})}
        url_busca = com_faixa_de_preco(dados["url"], dados.get("preco_min"), dados.get("preco_max"))
        for pagina in range(1, int(dados.get("paginas") or 5) + 1):
            try:
                html = cliente.get(url_pagina(url_busca, pagina), parar_em=BLOQUEIO)
                if pagina <= 2:
                    debug(f"{NOME}-u{n}-p{pagina}.html", html)
                novos = [i for i in extrair(html) if i.id not in vistos]
            except ErroHttp as erro:
                log.warning("OLX parou na URL %d, página %d (%s); %d anúncios até aqui", n, pagina, erro, len(resultado))
                if not resultado:
                    raise
                return resultado
            except ValueError as erro:  # captcha ou página em outro formato
                falhas.append(erro)
                log.warning("OLX URL %d: página %d ilegível (%s)", n, pagina, erro)
                break
            vistos.update(i.id for i in novos)
            resultado.extend(novos)
            if not novos or (cidades and "*" not in cidades and not any(normalizar(i.cidade) in cidades for i in novos)):
                break
    if not resultado and falhas:
        raise falhas[0]
    return resultado
