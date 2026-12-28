"""Sites da Loft/Vista (Ramon Garcias): o mapa do site lista os imóveis e cada página tem os dados no texto.

O robots.txt desses sites pede para robôs não usarem a busca, então a lista vem do mapa do site.
"""
from __future__ import annotations

import html as html_
import logging
import re
from urllib.parse import urljoin, urlsplit

from ...modelos import Imovel
from ...texto import area_de, normalizar, para_int, slug, tipo_de
from . import prefixo_id

FONTE = "imobiliarias"
log = logging.getLogger(__name__)
PAUSA_S = 1.0  # são páginas pequenas, e centenas delas: com a pausa comum levaria meia hora
IMOVEIS_MAX = 450
FALHAS_SEGUIDAS_MAX = 5
_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
_SEM_TEXTO = re.compile(r"<(script|style|svg|head)\b.*?</\1>", re.S | re.I)
_TAGS = re.compile(r"\s*(?:<[^>]+>\s*)+")
_CODIGO = re.compile(r"Cód: (\w+)")
_LOCAL = re.compile(r"(?:(.*), )?(.+) - ([A-Z]{2})")
_CONTAGEM = re.compile(r"(\d+) (Dormitório|Suíte|Banheiro|Vaga)s?")
_QUARTOS_NO_TITULO = re.compile(r"(\d+)\s+quartos?\b", re.I)
_FOTO = re.compile(r'<meta property="og:image" content="([^"]+)"')


def _textos(html: str) -> list[str]:
    limpo = _TAGS.sub("\n", _SEM_TEXTO.sub(" ", html).replace("<!-- -->", ""))
    return [" ".join(html_.unescape(t).split()) for t in limpo.split("\n") if t.strip()]


def _depois_de(textos: list[str], rotulo: str) -> str:
    """Valor escrito logo depois do rótulo: 'Área Total', '360m²'."""
    return textos[textos.index(rotulo) + 1] if rotulo in textos[:-1] else ""


def _quartos(contagens: dict[str, int], titulo: str) -> int | None:
    """Parte dos cadastros só conta a suíte, ou esquece dela no total: vale o maior número informado."""
    no_titulo = _QUARTOS_NO_TITULO.search(titulo)
    return max(contagens.get("Dormitório", 0), contagens.get("Suíte", 0), int(no_titulo.group(1)) if no_titulo else 0) or None


def converter(html: str, url: str, vendedor: str) -> Imovel | None:
    """None se não está à venda ou não tem preço."""
    textos = _textos(html)
    inicio = next((n for n, t in enumerate(textos) if _CODIGO.fullmatch(t)), None)
    if inicio is None or inicio < 2 or textos[inicio - 1] != "Venda":
        return None
    dados = textos[inicio:textos.index("Descrição", inicio) if "Descrição" in textos[inicio:] else None]
    preco, local = para_int(_depois_de(dados, "Valor venda")), next((m for t in dados[2:5] if (m := _LOCAL.fullmatch(t))), None)
    if not preco or not local:
        return None
    titulo, tipo = dados[1], tipo_de(textos[inicio - 2])
    total, privativa = area_de(_depois_de(dados, "Área Total")), area_de(_depois_de(dados, "Área Privativa"))
    contagens = {m.group(2): int(m.group(1)) for t in dados if (m := _CONTAGEM.fullmatch(t))}
    foto = _FOTO.search(html)
    return Imovel(
        fonte=FONTE,
        id=f"{prefixo_id(url)}-{_CODIGO.fullmatch(dados[0]).group(1)}",
        titulo=titulo,
        preco=preco,
        url=url,
        tipo=tipo,
        cidade=local.group(2),
        estado=local.group(3),
        bairro=local.group(1) or "",
        # Em casa, a área total costuma ser a do lote: sem a privativa, melhor não informar.
        area=privativa if tipo == "casa" else (total or privativa) if tipo in ("terreno", "rural") else (privativa or total),
        quartos=_quartos(contagens, titulo) if tipo not in ("terreno", "comercial") else None,
        banheiros=contagens.get("Banheiro"),
        vagas=contagens.get("Vaga"),
        condominio=para_int(_depois_de(dados, "Condomínio")) or None,
        vendedor=vendedor,
        tipo_vendedor="imobiliaria",
        foto=html_.unescape(foto.group(1)) if foto else "",
    )


def _links(cliente, base: str, cidade: str) -> list[str]:
    """Imóveis da cidade no mapa do site, dos alterados há menos tempo para os mais antigos."""
    mesmo_site = urlsplit(base).netloc
    mapas = [m for m in _LOC.findall(cliente.get(urljoin(base, "/sitemap.xml"), pausa_s=PAUSA_S)) if "/imoveis" in m]
    links = [link for mapa in mapas if urlsplit(mapa).netloc == mesmo_site
             for link in _LOC.findall(cliente.get(mapa, pausa_s=PAUSA_S))]
    na_cidade = f"-{slug(cidade)}-"
    return [link for link in dict.fromkeys(links)
            if "/imovel/" in link and na_cidade in normalizar(link) and urlsplit(link).netloc == mesmo_site]


def coletar(cliente, entrada: dict, debug) -> list[Imovel]:
    base, resultado, falhas = entrada["url"], [], 0
    vendedor = entrada.get("vendedor") or prefixo_id(base)
    links = _links(cliente, base, entrada.get("cidade", "Sete Lagoas"))
    if len(links) > IMOVEIS_MAX:
        log.warning("%s: lendo %d dos %d imóveis", base, IMOVEIS_MAX, len(links))
    for n, link in enumerate(links[:IMOVEIS_MAX]):
        try:
            html = cliente.get(link, pausa_s=PAUSA_S)
        except Exception as erro:  # um imóvel fora do ar não derruba os outros
            falhas += 1
            log.warning("Imóvel %s ignorado: %s", link, erro)
            if falhas >= FALHAS_SEGUIDAS_MAX:
                log.warning("%s: %d falhas seguidas, parando", base, falhas)
                break
            continue
        falhas = 0
        if n == 0:
            debug(f"loft-{prefixo_id(base)}.html", html)
        resultado.append(converter(html, link, vendedor))
    return [i for i in resultado if i]
