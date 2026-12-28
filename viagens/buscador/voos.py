"""Compara o preço dos voos em sites de pesquisa (páginas de rota liberadas no robots.txt)."""
from __future__ import annotations

import html
import logging
import re
from datetime import date

from .http import ErroHttp

log = logging.getLogger(__name__)
MINIMO_DE_FONTES = 3
SITES = {
    "kayak": ("Kayak", "https://www.kayak.com.br/voos/"),
    "momondo": ("Momondo", "https://www.momondo.com.br/passagem/"),
    "mundi": ("Mundi", "https://www.mundi.com.br/voos/"),
}

_R = r"R\$ ?(\d[\d.]*\d)"
# Em cada site: menor ida e volta e faixa normal de ida e volta.
_PADROES = {
    "kayak": (rf"Ida e volta mais barata {_R}",
              rf"Ida e volta mais barata R\$ ?[\d.]+ Preços típicos: {_R} ?- ?{_R}"),
    "momondo": (rf"preço mais baixo encontrado recentemente para esta rota foi {_R}",
                rf"preços típicos costumam variar de {_R} a {_R}"),
    "mundi": (rf"Ida e volta a partir de {_R}",
              rf"geralmente custam entre {_R} e {_R}"),
}


def _texto(pagina: str) -> str:
    sem_codigo = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", sem_codigo)).split())


def _valor(numero: str) -> int:
    return int(numero.replace(".", ""))


def ler(site: str, pagina: str) -> dict | None:
    texto = _texto(pagina)
    menor, faixa = (re.search(p, texto) for p in _PADROES[site])
    if not (menor and faixa):
        return None
    return {"nome": SITES[site][0], "menor": _valor(menor.group(1)),
            "normal_de": _valor(faixa.group(1)), "normal_ate": _valor(faixa.group(2))}


def _consultar(site: str, url: str, cliente) -> dict | None:
    try:
        lido = ler(site, cliente.get(url, parar_em=frozenset({403, 429})))
    except ErroHttp as erro:
        log.warning("%s falhou: %s", site, erro)
        return None
    if not lido:
        log.warning("%s: preços não encontrados em %s", site, url)
        return None
    return {**lido, "link": url}


def _media(lidos: list[dict], campo: str) -> int:
    return round(sum(x[campo] for x in lidos) / len(lidos))


def _opcao(opcao: dict, cliente, hoje: date) -> dict:
    if not opcao.get("fontes_voo"):
        return opcao
    lidos = [x for s, u in opcao["fontes_voo"].items() if (x := _consultar(s, u, cliente))]
    if len(lidos) < MINIMO_DE_FONTES:
        log.warning("Só %d fonte(s) de voo, fica o preço do arquivo", len(lidos))
        return opcao
    nomes = [x["nome"] for x in lidos]
    return {
        **opcao, "preco": _media(lidos, "menor"), "comparacao": lidos,
        "faixa_normal": {"de": _media(lidos, "normal_de"), "ate": _media(lidos, "normal_ate")},
        "fonte": f"média de {', '.join(nomes[:-1])} e {nomes[-1]}",
        "visto_em": hoje.isoformat(), "confirmado": False,
    }


def atualizar(dados: dict, cliente, hoje: date) -> dict:
    return {**dados, "rotas": [
        {**rota, "opcoes": [_opcao(o, cliente, hoje) for o in rota["opcoes"]]} for rota in dados["rotas"]
    ]}
