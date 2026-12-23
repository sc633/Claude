"""Lê as saídas de ônibus nas páginas de rota da Buser (liberadas no robots.txt do site)."""
from __future__ import annotations

import html
import logging
import re
from datetime import date

from .http import ErroHttp

log = logging.getLogger(__name__)
PREFIXO = "https://www.buser.com.br/onibus/belo-horizonte-mg/"
SAIDAS_NO_SITE = 3

_CARTAO = 'data-testid="grupo-card"'
_CAMPOS = {
    "preco": re.compile(r'class="p-preco"[^>]*>\s*R\$\s*([\d.]+,\d{2})'),
    "dia": re.compile(r'class="ird-dia"[^>]*>\s*<span[^>]*>\s*(\d{2}/\d{2})'),
    "hora": re.compile(r'class="ird-hora"[^>]*>\s*(\d{2}:\d{2})'),
    "duracao": re.compile(r'class="duracao-ida[^>]*>\s*([^<]+)'),
    "embarque": re.compile(r'class="ir-endereco is-origem"[^>]*>\s*<p[^>]*>([^<]+)'),
    "poltrona": re.compile(r'class="mr-half"[^>]*>([^<]+)'),
}


def minutos(texto: str) -> int | None:
    achado = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)min)?", texto.strip())
    if not achado or not any(achado.groups()):
        return None
    return int(achado.group(1) or 0) * 60 + int(achado.group(2) or 0)


def data_iso(dia_mes: str, hoje: date) -> str | None:
    dia, mes = (int(n) for n in dia_mes.split("/"))
    try:
        data = date(hoje.year, mes, dia)
        return (data if data >= hoje else date(hoje.year + 1, mes, dia)).isoformat()
    except ValueError:
        return None


def _saida(cartao: str, hoje: date) -> dict | None:
    achados = {nome: regex.search(cartao) for nome, regex in _CAMPOS.items()}
    if not all(achados.values()):  # esgotada ou layout novo
        return None
    campos = {nome: html.unescape(a.group(1)).strip() for nome, a in achados.items()}
    data, duracao = data_iso(campos["dia"], hoje), minutos(campos["duracao"])
    if not data or not duracao:
        return None
    return {
        "preco": float(campos["preco"].replace(".", "").replace(",", ".")),
        "data": data, "hora": campos["hora"], "duracao_min": duracao,
        "embarque": campos["embarque"], "poltrona": campos["poltrona"],
    }


def ler(pagina: str, hoje: date) -> list[dict]:
    """Saídas da página, da mais barata para a mais cara, sem repetidas."""
    lidas = (_saida(c, hoje) for c in pagina.split(_CARTAO)[1:])
    unicas = {tuple(s.values()): s for s in lidas if s}
    return sorted(unicas.values(), key=lambda s: (s["preco"], s["data"], s["hora"]))


def _opcao(opcao: dict, cliente, hoje: date) -> dict:
    if opcao.get("leitor") != "buser":
        return opcao
    try:
        saidas = ler(cliente.get(opcao["link"], parar_em=frozenset({403})), hoje)
    except ErroHttp as erro:
        log.warning("Buser falhou, fica o preço do arquivo: %s", erro)
        return opcao
    if not saidas:
        log.warning("Nenhuma saída em %s, fica o preço do arquivo", opcao["link"])
        return opcao
    log.info("%s: %d saídas, menor R$ %.2f", opcao["link"], len(saidas), saidas[0]["preco"])
    return {
        **opcao, "preco": saidas[0]["preco"], "duracao_min": saidas[0]["duracao_min"],
        "fonte": "Buser", "visto_em": hoje.isoformat(), "confirmado": True,
        "saidas": saidas[:SAIDAS_NO_SITE],
    }


def atualizar(dados: dict, cliente, hoje: date) -> dict:
    return {**dados, "rotas": [
        {**rota, "opcoes": [_opcao(o, cliente, hoje) for o in rota["opcoes"]]} for rota in dados["rotas"]
    ]}
