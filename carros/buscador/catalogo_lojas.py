"""Catálogo de lojas: cadastro manual (lojas.yaml) + lojas vistas nos anúncios."""
from __future__ import annotations

from pathlib import Path

import yaml

from .modelos import Anuncio
from .texto import normalizar

CAMPOS = ("nome", "endereco", "telefone", "instagram", "facebook", "site", "alerta")


def carregar(caminho: str | Path) -> list[dict]:
    arquivo = Path(caminho)
    if not arquivo.exists():
        return []
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8")) or {}
    lojas = []
    for tipo, chave in (("Concessionária", "concessionarias"), ("Multimarcas", "multimarcas")):
        for item in dados.get(chave) or []:
            if not isinstance(item, dict) or not item.get("nome"):
                continue
            lojas.append({
                **{c: item.get(c) or "" for c in CAMPOS},
                "tipo": tipo,
                "marcas": list(item.get("marcas") or []),
                "apelidos": [normalizar(a) for a in item.get("apelidos") or []],
            })
    return lojas


def com_perfis(catalogo: list[dict], perfis: dict[str, dict]) -> list[dict]:
    """Junta ao cadastro o que veio da bio do Instagram (site, texto, seguidores)."""
    novo = []
    for loja in catalogo:
        p = perfis.get(loja.get("instagram") or "")
        if not p:
            novo.append(loja)
            continue
        novo.append({
            **loja,
            "site": loja.get("site") or p.get("site") or "",
            "bio": p.get("bio") or "",
            "seguidores": p.get("seguidores"),
            "fora_do_ramo": not p.get("de_carro", True),
        })
    return novo


def sites_para_ler(catalogo: list[dict]) -> list[dict]:
    """Sites próprios das lojas (cadastro ou bio), para procurar anúncios estruturados."""
    vistos, urls = set(), []
    for loja in catalogo:
        site = (loja.get("site") or "").strip()
        if site.startswith(("http://", "https://")) and site not in vistos and not loja.get("fora_do_ramo"):
            vistos.add(site)
            urls.append({"url": site, "vendedor": loja["nome"], "cidade": "Sete Lagoas"})
    return urls


def _nomes(loja: dict) -> set[str]:
    return {normalizar(loja["nome"]), *loja.get("apelidos", [])}


def _achar(vendedor: str, catalogo: list[dict]) -> dict | None:
    alvo = normalizar(vendedor)
    for loja in catalogo:
        if alvo in _nomes(loja):
            return loja
    return None


def agregar(anuncios: list[Anuncio], catalogo: list[dict]) -> list[dict]:
    """Uma entrada por loja, com quantos carros ela tem no site e o mais barato."""
    por_nome: dict[str, dict] = {
        loja["nome"]: {**{k: v for k, v in loja.items() if k != "apelidos"}, "carros": 0, "preco_min": None,
                       "vendedores": []}
        for loja in catalogo
    }
    for anuncio in anuncios:
        if not anuncio.vendedor:
            continue
        loja = _achar(anuncio.vendedor, catalogo)
        nome = loja["nome"] if loja else anuncio.vendedor.strip().title()
        atual = por_nome.setdefault(nome, {
            **{c: "" for c in CAMPOS}, "nome": nome, "tipo": "Loja", "marcas": [],
            "carros": 0, "preco_min": None, "vendedores": [],
        })
        precos = [p for p in (atual["preco_min"], anuncio.preco) if p]
        vendedores = atual["vendedores"] if anuncio.vendedor in atual["vendedores"] else [*atual["vendedores"], anuncio.vendedor]
        por_nome[nome] = {**atual, "carros": atual["carros"] + 1, "preco_min": min(precos), "vendedores": vendedores}
    return sorted(por_nome.values(), key=lambda l: (-l["carros"], normalizar(l["nome"])))
