"""Instagram: posts de lojas via API oficial da Meta (Business Discovery).

Precisa dos segredos IG_TOKEN (token de acesso) e IG_USER_ID (id da sua conta
profissional). Sem eles, a fonte não faz nada.
"""
from __future__ import annotations

import json
import logging
import os
import re
from urllib.parse import quote

from ..modelos import Anuncio
from ..texto import ano_de, para_int

NOME = "instagram"
log = logging.getLogger(__name__)
API = "https://graph.facebook.com/v21.0/{usuario}?fields={campos}&access_token={token}"
CAMPOS = (
    "business_discovery.username({conta}){{username,name,"
    "media.limit({limite}){{id,caption,media_type,media_url,thumbnail_url,permalink,timestamp}}}}"
)
_PRECO = re.compile(r"R\$\s*([\d.]{4,}(?:,\d{2})?)", re.I)
_PRECO_MIL = re.compile(r"(\d{2,3})\s*mil\b(?!\s*km)", re.I)
_KM = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d{4,6}|\d{1,3}\s*mil)\s*km", re.I)
PRECO_MIN, PRECO_MAX = 5_000, 500_000


def preco_da_legenda(texto: str) -> int | None:
    candidatos = [para_int(v) for v in _PRECO.findall(texto)]
    candidatos += [int(v) * 1000 for v in _PRECO_MIL.findall(texto)]
    validos = [v for v in candidatos if v and PRECO_MIN <= v <= PRECO_MAX]
    return min(validos) if validos else None


def km_da_legenda(texto: str) -> int | None:
    achado = _KM.search(texto)
    if not achado:
        return None
    valor = achado.group(1)
    return para_int(valor) * 1000 if "mil" in valor.lower() else para_int(valor)


def converter(post: dict, loja: str) -> Anuncio | None:
    legenda = str(post.get("caption") or "").strip()
    preco = preco_da_legenda(legenda)
    if not preco or not post.get("permalink"):
        return None
    primeira = next((l.strip() for l in legenda.splitlines() if l.strip()), legenda)
    foto = post.get("thumbnail_url") if post.get("media_type") == "VIDEO" else post.get("media_url")
    return Anuncio(
        fonte=NOME,
        id=str(post.get("id") or post["permalink"]),
        titulo=primeira[:90],
        preco=preco,
        url=str(post["permalink"]),
        cidade="Sete Lagoas",
        estado="MG",
        ano=ano_de(legenda),
        km=km_da_legenda(legenda),
        versao=legenda[:400],
        vendedor=loja,
        tipo_vendedor="loja",
        foto=str(foto or ""),
    )


def extrair(texto_json: str, loja: str) -> list[Anuncio]:
    dados = json.loads(texto_json)
    posts = (((dados.get("business_discovery") or {}).get("media") or {}).get("data")) or []
    return [a for a in (converter(p, loja) for p in posts if isinstance(p, dict)) if a]


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    token, usuario = os.environ.get("IG_TOKEN"), os.environ.get("IG_USER_ID")
    if not token or not usuario:
        log.info("Instagram sem token (segredos IG_TOKEN/IG_USER_ID): pulando")
        return []
    resultado: list[Anuncio] = []
    for conta in opcoes.get("contas") or []:
        campos = CAMPOS.format(conta=conta["instagram"], limite=int(opcoes.get("posts_por_conta", 25)))
        url = API.format(usuario=usuario, campos=quote(campos, safe="(){},."), token=token)
        try:
            resultado.extend(extrair(cliente.get(url), conta["nome"]))
        except Exception as erro:  # conta pessoal, inexistente ou sem permissão
            log.warning("Instagram @%s ignorado: %s", conta["instagram"], erro)
    return resultado
