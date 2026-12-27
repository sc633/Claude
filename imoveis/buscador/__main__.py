"""Executa a busca de imóveis e gera o site.

Uso: python -m buscador --config config.yaml --saida _site [--anterior URL] [--debug dir]
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from collections import Counter
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import empreendimentos, filtros, historico, leiloes, referencia
from .config import Config, carregar
from .fontes import FONTES
from .http import Cliente
from .modelos import Imovel

log = logging.getLogger("buscador")
FUSO = ZoneInfo("America/Sao_Paulo")
PASTA_SITE = Path(__file__).resolve().parent.parent / "site"


def sem_fontes(cfg: Config, puladas: list[str]) -> Config:
    """Marca fontes que não serão lidas agora: os anúncios delas continuam vindo do histórico."""
    fontes = {n: {**o, "pulada": True} if n in puladas else o for n, o in cfg.fontes.items()}
    return replace(cfg, fontes=fontes)


def _gravador_debug(pasta: Path | None):
    def gravar(nome: str, conteudo: str) -> None:
        if pasta:
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / nome).write_text(conteudo, encoding="utf-8")

    return gravar


def coletar_tudo(cfg: Config, cliente, debug) -> tuple[list[Imovel], list[dict]]:
    """Roda cada fonte ativa. Uma fonte quebrada não derruba as outras."""
    imoveis: list[Imovel] = []
    status: list[dict] = []
    for nome, coletar in FONTES.items():
        opcoes = cfg.fontes.get(nome) or {}
        if not opcoes.get("ativo", False):
            continue
        if opcoes.get("pulada"):
            log.info("%s: não é a vez de ler nesta rodada", nome)
            status.append({"fonte": nome, "ok": True, "coletados": 0, "pulada": True})
            continue
        opcoes = {"preco_max": cfg.preco_max, "preco_min": cfg.preco_min, "cidades": cfg.todas_as_cidades(), **opcoes}
        try:
            achados = coletar(cliente, opcoes, debug)
        except Exception as erro:
            log.exception("Fonte %s falhou", nome)
            status.append({"fonte": nome, "ok": False, "erro": str(erro)[:300]})
            continue
        imoveis.extend(achados)
        status.append({"fonte": nome, "ok": True, "coletados": len(achados)})
        log.info("%s: %d anúncios coletados", nome, len(achados))
        log.info("%s: tipos %s, cidades %s", nome, dict(Counter(i.tipo for i in achados)),
                 dict(Counter(i.cidade for i in achados).most_common(4)))
    return imoveis, status


def montar_dados(cfg: Config, imoveis: list[Imovel], status: list[dict], agora: datetime) -> dict:
    por_fonte: dict[str, int] = {}
    for i in imoveis:
        por_fonte[i.fonte] = por_fonte.get(i.fonte, 0) + 1
    return {
        "gerado_em": agora.isoformat(timespec="minutes"),
        "busca": {"preco_max": cfg.preco_max, "cidades": list(cfg.cidades), "tipos": list(cfg.tipos),
                  "por_tipo": {t: {"preco_max": r.preco_max} for t, r in cfg.por_tipo.items()}},
        "financiamento": cfg.financiamento,
        "favoritos": [f.nome for f in cfg.favoritos],
        "fontes": [{**s, "no_filtro": por_fonte.get(s["fonte"], 0)} for s in status],
        "anuncios": referencia.anotar(imoveis),
    }


def executar(cfg: Config, saida: Path, anterior_origem: str | None, cliente, debug, agora: datetime) -> dict:
    anterior = historico.carregar_anterior(anterior_origem)
    brutos, status = coletar_tudo(cfg, cliente, debug)
    if not brutos and anterior.get("anuncios"):
        log.error("Nenhuma fonte trouxe anúncios; mantendo a lista anterior")
        dados = {**anterior, "fontes": [{**s, "no_filtro": 0} for s in status]}
    else:
        hoje = agora.date().isoformat()
        mesclados = historico.mesclar(filtros.aplicar(brutos, cfg), anterior, hoje)
        vistos_agora = {i.chave for i in brutos}  # vieram agora, mesmo que fora do filtro
        mantidos = filtros.aplicar(historico.recentes_nao_vistos(mesclados, anterior, hoje, vistos_agora), cfg)
        mantidos = filtros.sem_os_ja_presentes(mantidos, mesclados)  # republicado com outro código
        lista = referencia.sem_favorito_duvidoso(mesclados + mantidos)
        dados = montar_dados(cfg, filtros.ordenar(lista, cfg), status, agora)
        cabem = Counter(i.fonte for i in map(filtros.com_dados_plausiveis, brutos) if filtros.passa_filtros(i, cfg))
        log.info("Lidos agora que passam no filtro, antes de juntar os repetidos: %s", dict(cabem))
    dados = {**dados, "leiloes": leiloes.atualizar(cliente, anterior.get("leiloes"), agora), **empreendimentos.carregar()}
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "anuncios.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copytree(PASTA_SITE, saida, dirs_exist_ok=True)
    return dados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--saida", default="_site")
    parser.add_argument("--anterior", help="URL ou caminho do anuncios.json anterior")
    parser.add_argument("--debug", help="pasta para salvar páginas brutas")
    parser.add_argument("--pular", action="append", default=[], help="fonte que não é a vez de ler nesta rodada")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    cfg = sem_fontes(carregar(args.config), args.pular)
    debug = _gravador_debug(Path(args.debug) if args.debug else None)
    try:
        dados = executar(cfg, Path(args.saida), args.anterior, Cliente(), debug, datetime.now(FUSO))
    except historico.HistoricoIndisponivel as erro:
        log.error("Site publicado fora do ar (%s); nada foi publicado para não apagar o histórico", erro)
        return 2
    log.info("%d imóveis no site", len(dados.get("anuncios") or []))
    return 0 if any(s["ok"] and not s.get("pulada") for s in dados["fontes"]) else 1


if __name__ == "__main__":
    sys.exit(main())
