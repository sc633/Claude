"""Leitores de plataformas de sites de imobiliárias (cada uma serve várias imobiliárias)."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

_BAIRRO = re.compile(r"\bbairro\s+([^,|]+)", re.I)


def prefixo_id(url: str) -> str:
    """'https://www.inovaeimoveis.com.br/x' -> 'inovaeimoveis': separa os códigos de cada imobiliária."""
    return urlsplit(url).netloc.removeprefix("www.").split(".")[0]


def bairro_do_texto(texto: str) -> str:
    """'Casa para Venda, em Sete Lagoas, bairro INTERLAGOS, 1 dormitório' -> 'Interlagos'."""
    achado = _BAIRRO.search(texto or "")
    if not achado:
        return ""
    bairro = " ".join(achado.group(1).split())
    return bairro.title() if bairro.isupper() else bairro
