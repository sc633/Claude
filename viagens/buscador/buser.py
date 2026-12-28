"""Lê as saídas de ônibus nas páginas de rota da Buser (liberadas no robots.txt do site)."""
from __future__ import annotations

import html
import logging
import re
from datetime import date, datetime, timedelta

from .http import ErroHttp

log = logging.getLogger(__name__)
BASE = "https://www.buser.com.br/onibus/"
PREFIXO = f"{BASE}belo-horizonte-mg/"
VIAGENS_NO_SITE = 3
ANTECEDENCIA = timedelta(days=14)
SEXTA = 4
ESTADIA_MAXIMA = timedelta(days=15)
BATE_E_VOLTA_MIN = 180  # até 3 h de estrada, voltar no mesmo dia é razoável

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


def link_volta(link: str) -> str:
    return f"{BASE}{link.removeprefix(PREFIXO)}/belo-horizonte-mg"


def _momento(saida: dict) -> datetime:
    return datetime.fromisoformat(f"{saida['data']}T{saida['hora']}")


def _combina(ida: dict, volta: dict) -> bool:
    chegada = _momento(ida) + timedelta(minutes=ida["duracao_min"])
    partida = _momento(volta)
    if not chegada < partida <= chegada + ESTADIA_MAXIMA:
        return False
    return ida["duracao_min"] <= BATE_E_VOLTA_MIN or partida.date() > chegada.date()


def viagens(idas: list[dict], voltas: list[dict]) -> list[dict]:
    """Melhor volta possível para cada ida, da viagem mais barata para a mais cara."""
    pares = []
    for ida in idas:
        possiveis = [v for v in voltas if _combina(ida, v)]
        if possiveis:
            volta = min(possiveis, key=lambda v: (v["preco"], v["data"], v["hora"]))
            pares.append({"preco": round(ida["preco"] + volta["preco"], 2), "ida": ida, "volta": volta})
    return sorted(pares, key=lambda p: (p["preco"], p["ida"]["data"], p["ida"]["hora"]))


def fim_de_semana(hoje: date) -> tuple[date, date]:
    """Sexta e domingo do primeiro fim de semana depois da antecedência mínima."""
    base = hoje + ANTECEDENCIA
    sexta = base + timedelta(days=(SEXTA - base.weekday()) % 7)
    return sexta, sexta + timedelta(days=2)


def _buscar(ida: str, volta: str, cliente, hoje: date) -> list[dict]:
    idas, voltas = (ler(cliente.get(u, parar_em=frozenset({403})), hoje) for u in (ida, volta))
    return viagens(idas, voltas)


def _opcao(opcao: dict, cliente, hoje: date) -> dict:
    if opcao.get("leitor") != "buser":
        return opcao
    ida, volta = opcao["link"], link_volta(opcao["link"])
    try:
        pares = _buscar(ida, volta, cliente, hoje)
        if not pares:  # rotas cheias mostram só o próximo dia: consulta um fim de semana
            sexta, domingo = fim_de_semana(hoje)
            ida, volta = f"{ida}?ida={sexta}", f"{volta}?ida={domingo}"
            pares = _buscar(ida, volta, cliente, hoje)
    except ErroHttp as erro:
        log.warning("Buser falhou, fica o preço do arquivo: %s", erro)
        return opcao
    if not pares:
        log.warning("Nenhuma ida e volta em %s, fica o preço do arquivo", opcao["link"])
        return opcao
    log.info("%s: %d ida(s) e volta(s), menor R$ %.2f", ida, len(pares), pares[0]["preco"])
    return {
        **opcao, "preco": pares[0]["preco"], "duracao_min": pares[0]["ida"]["duracao_min"],
        "fonte": "Buser", "visto_em": hoje.isoformat(), "confirmado": True, "estimado": False,
        "link": ida, "link_volta": volta, "viagens": pares[:VIAGENS_NO_SITE],
    }


def atualizar(dados: dict, cliente, hoje: date) -> dict:
    return {**dados, "rotas": [
        {**rota, "opcoes": [_opcao(o, cliente, hoje) for o in rota["opcoes"]]} for rota in dados["rotas"]
    ]}
