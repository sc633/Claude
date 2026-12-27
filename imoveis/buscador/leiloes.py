"""Leilões de terrenos e imóveis públicos em Sete Lagoas, lidos do PNCP (portal oficial de licitações).

A consulta é aberta, sem senha: https://pncp.gov.br/api/consulta/swagger-ui/index.html
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlsplit

from .texto import normalizar

log = logging.getLogger(__name__)
API = "https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao"
SETE_LAGOAS_IBGE = "3167202"
MODALIDADES = (1, 13)  # leilão eletrônico e presencial
DIAS_LIDOS = 364  # a consulta aceita no máximo um ano
POR_PAGINA = 50
PAGINAS_MAX = 5
# "Bens móveis inservíveis" (carros, sucata) também é leilão da prefeitura, mas não interessa aqui.
PALAVRAS = ("terreno", "imovel", "imoveis", "lotes urbanos", "gleba")


def _consultar(cliente, modalidade: int, inicio: str, fim: str) -> list[dict]:
    achados: list[dict] = []
    for pagina in range(1, PAGINAS_MAX + 1):
        parametros = {"dataInicial": inicio, "dataFinal": fim, "codigoModalidadeContratacao": modalidade,
                      "codigoMunicipioIbge": SETE_LAGOAS_IBGE, "pagina": pagina, "tamanhoPagina": POR_PAGINA}
        texto = cliente.get(f"{API}?{urlencode(parametros)}")
        resposta = json.loads(texto) if texto.strip() else {}  # sem nenhum leilão, vem vazio
        achados.extend(resposta.get("data") or [])
        if pagina >= (resposta.get("totalPaginas") or 0):
            break
    return achados


def _de_imovel(compra: dict) -> bool:
    palavras = normalizar(str(compra.get("objetoCompra") or ""))
    return any(f" {p}" in f" {palavras}" for p in PALAVRAS)


def _link_seguro(url: object) -> str:
    return str(url) if urlsplit(str(url or "")).scheme in ("http", "https") else ""


def converter(compra: dict) -> dict:
    orgao = compra.get("orgaoEntidade") or {}
    ano, numero = compra.get("anoCompra"), compra.get("numeroCompra")
    return {
        "id": str(compra["numeroControlePNCP"]),
        "numero": f"{numero}/{ano}",
        "orgao": str(orgao.get("razaoSocial") or ""),
        "objeto": str(compra.get("objetoCompra") or ""),
        "situacao": str(compra.get("situacaoCompraNome") or ""),
        "publicado_em": str(compra.get("dataPublicacaoPncp") or "")[:10],
        "sessao": str(compra.get("dataEncerramentoProposta") or ""),  # horário de Brasília
        "edital": f"https://pncp.gov.br/app/editais/{orgao.get('cnpj')}/{ano}/{compra.get('sequencialCompra')}",
        "lances": _link_seguro(compra.get("linkSistemaOrigem")),
    }


def atualizar(cliente, anterior: dict | None, agora: datetime) -> dict:
    """Lê os leilões do último ano. Se o portal falhar, mantém os que já estavam no site e avisa."""
    anterior = anterior or {}
    fim, inicio = agora.strftime("%Y%m%d"), (agora - timedelta(days=DIAS_LIDOS)).strftime("%Y%m%d")
    try:
        compras = [c for m in MODALIDADES for c in _consultar(cliente, m, inicio, fim)]
        lista = [converter(c) for c in compras if _de_imovel(c)]
    except Exception as erro:
        log.exception("Leilões: o PNCP não respondeu")
        return {"lista": anterior.get("lista") or [], "conferido_em": anterior.get("conferido_em"), "erro": str(erro)[:200]}
    log.info("Leilões: %d lidos no PNCP, %d de terrenos ou imóveis", len(compras), len(lista))
    return {"lista": sorted(lista, key=lambda x: x["sessao"], reverse=True),
            "conferido_em": agora.isoformat(timespec="minutes")}
