"""Lê e confere o viagens.yaml."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml

from .buser import PREFIXO as PREFIXO_BUSER
from .voos import SITES as SITES_DE_VOO

CATEGORIAS = ("aviao", "onibus", "trem")
LEITORES = {"buser": PREFIXO_BUSER}
TEXTOS_ROTA = ("id", "origem", "destino", "uf", "porque")
TEXTOS_OPCAO = ("nome", "saida", "chegada", "fonte")


class ErroConfig(ValueError):
    pass


def _textos(item: dict, campos: tuple[str, ...], onde: str) -> None:
    for campo in campos:
        if not isinstance(item.get(campo), str) or not item[campo].strip():
            raise ErroConfig(f"{onde}: '{campo}' precisa ser um texto")


def _positivo(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and valor > 0


def _data(valor, onde: str) -> str:
    try:
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError as erro:
        raise ErroConfig(f"{onde}: 'visto_em' precisa ser uma data (AAAA-MM-DD)") from erro


def _comparacao(sites, faixa, onde: str) -> None:
    def tem_precos(item, campos) -> bool:
        return isinstance(item, dict) and all(type(item.get(c)) is int and item[c] > 0 for c in campos)

    valido = (
        tem_precos(faixa, ("de", "ate"))
        and isinstance(sites, list) and sites
        and all(tem_precos(s, ("menor", "normal_de", "normal_ate")) and s.get("nome")
                and str(s.get("link")).startswith("https://") for s in sites)
    )
    if not valido:
        raise ErroConfig(f"{onde}: 'comparacao' e 'faixa_normal' andam juntos, com todos os preços e links")


def _fontes_voo(fontes, onde: str) -> None:
    valido = isinstance(fontes, dict) and all(
        site in SITES_DE_VOO and str(url).startswith(SITES_DE_VOO[site][1]) for site, url in fontes.items()
    )
    if not valido:
        raise ErroConfig(f"{onde}: 'fontes_voo' aceita {', '.join(SITES_DE_VOO)}, cada um com o link do próprio site")


def _opcao(opcao, categorias: list[str], rota: str) -> dict:
    if not isinstance(opcao, dict):
        raise ErroConfig(f"{rota}: opção inválida")
    onde = f"{rota} / {opcao.get('nome') or 'sem nome'}"
    _textos(opcao, TEXTOS_OPCAO, onde)
    if opcao.get("categoria") not in categorias:
        raise ErroConfig(f"{onde}: 'categoria' desconhecida: {opcao.get('categoria')}")
    for campo in ("preco", "duracao_min"):
        if not _positivo(opcao.get(campo)):
            raise ErroConfig(f"{onde}: '{campo}' precisa ser um número maior que zero")
    opcao = {"estimado": False, **opcao}
    for campo in ("preco_fixo", "confirmado", "estimado"):
        if not isinstance(opcao.get(campo), bool):
            raise ErroConfig(f"{onde}: '{campo}' precisa ser true ou false")
    if not str(opcao.get("link") or "").startswith("https://"):
        raise ErroConfig(f"{onde}: 'link' precisa começar com https://")
    leitor = opcao.get("leitor") or ""
    if leitor and (leitor not in LEITORES or not opcao["link"].startswith(LEITORES[leitor])):
        raise ErroConfig(f"{onde}: 'leitor' desconhecido ou que não combina com o link")
    if "comparacao" in opcao or "faixa_normal" in opcao:
        _comparacao(opcao.get("comparacao"), opcao.get("faixa_normal"), onde)
    _fontes_voo(opcao.get("fontes_voo", {}), onde)
    return {**opcao, "leitor": leitor, "visto_em": _data(opcao.get("visto_em"), onde), "nota": opcao.get("nota") or ""}


def _foto(foto, onde: str) -> dict | None:
    if foto is None:
        return None
    if not isinstance(foto, dict):
        raise ErroConfig(f"{onde}: 'foto' inválida")
    _textos(foto, ("arquivo", "descricao", "autor", "licenca", "link"), f"{onde} / foto")
    if not re.fullmatch(r"fotos/[a-z0-9-]+\.jpg", foto["arquivo"]) or not foto["link"].startswith("https://"):
        raise ErroConfig(f"{onde}: 'foto' precisa de arquivo em fotos/ e link com https://")
    return dict(foto)


def _roteiro(itens, onde: str) -> list[dict]:
    if not isinstance(itens, list) or any(not isinstance(i, dict) for i in itens):
        raise ErroConfig(f"{onde}: 'roteiro' precisa ser uma lista de titulo e texto")
    for item in itens:
        _textos(item, ("titulo", "texto"), f"{onde} / roteiro")
    return list(itens)


def _paradas(itens, onde: str) -> list[str]:
    if not isinstance(itens, list) or any(not isinstance(i, str) or not i.strip() for i in itens):
        raise ErroConfig(f"{onde}: 'paradas' precisa ser uma lista de cidades")
    return list(itens)


def _rota(rota, categorias: list[str]) -> dict:
    if not isinstance(rota, dict):
        raise ErroConfig("rota inválida")
    onde = str(rota.get("id") or "rota sem id")
    _textos(rota, TEXTOS_ROTA, onde)
    if not isinstance(rota.get("opcoes"), list) or not rota["opcoes"]:
        raise ErroConfig(f"{onde}: precisa de ao menos uma opção")
    return {
        **rota,
        "foto": _foto(rota.get("foto"), onde),
        "paradas": _paradas(rota.get("paradas", []), onde),
        "roteiro": _roteiro(rota.get("roteiro", []), onde),
        "opcoes": [_opcao(o, categorias, onde) for o in rota["opcoes"]],
    }


def validar(dados) -> dict:
    if not isinstance(dados, dict):
        raise ErroConfig("arquivo vazio ou fora do formato")
    categorias = dados.get("categorias")
    if not isinstance(categorias, list) or not categorias or any(c not in CATEGORIAS for c in categorias):
        raise ErroConfig(f"'categorias' aceita: {', '.join(CATEGORIAS)}")
    rotas = dados.get("rotas")
    if not isinstance(rotas, list) or not rotas:
        raise ErroConfig("precisa de ao menos uma rota")
    validas = [_rota(r, categorias) for r in rotas]
    ids = [r["id"] for r in validas]
    if len(set(ids)) != len(ids):
        raise ErroConfig("há 'id' de rota repetido")
    if dados.get("destaque") not in ids:
        raise ErroConfig(f"'destaque' não é uma rota: {dados.get('destaque')}")
    return {"categorias": list(categorias), "destaque": dados["destaque"], "rotas": validas}


def carregar(caminho: Path) -> dict:
    return validar(yaml.safe_load(Path(caminho).read_text(encoding="utf-8")))
