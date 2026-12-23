"""Executa a busca e gera o site.

Uso: python -m buscador --config config.yaml --saida _site [--anterior URL] [--debug dir]
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import avaliacao, avisos, catalogo_lojas, filtros, historico
from .config import Config, carregar
from .fontes import FONTES, instagram
from .http import Cliente
from .modelos import Anuncio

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


def _rodar(nome: str, coletar, cliente, opcoes: dict, debug, anuncios: list, status: list):
    try:
        achados = coletar(cliente, opcoes, debug)
    except Exception as erro:  # uma fonte quebrada não derruba as outras
        log.exception("Fonte %s falhou", nome)
        status.append({"fonte": nome, "ok": False, "erro": str(erro)[:300]})
        return None
    extra = None
    if isinstance(achados, tuple):
        achados, extra = achados
    anuncios.extend(achados)
    status.append({"fonte": nome, "ok": True, "coletados": len(achados)})
    log.info("%s: %d anúncios coletados", nome, len(achados))
    return extra


def coletar_tudo(cfg: Config, cliente, debug, catalogo: list[dict] | None = None
                 ) -> tuple[list[Anuncio], list[dict], list[dict]]:
    """Roda as fontes. O Instagram vem antes dos sites: a bio de cada loja pode trazer o site dela."""
    anuncios: list[Anuncio] = []
    status: list[dict] = []
    catalogo = list(catalogo or [])
    ig = cfg.fontes.get("instagram") or {}
    if ig.get("ativo", False):
        contas = [l for l in catalogo if l.get("instagram")]
        perfis = _rodar("instagram", instagram.coletar_com_perfis, cliente, {**ig, "contas": contas},
                        debug, anuncios, status)
        catalogo = catalogo_lojas.com_perfis(catalogo, perfis or {})
        for loja in catalogo:
            if loja.get("fora_do_ramo"):
                log.warning("Loja %s: a bio do Instagram não fala de carro, confira o cadastro", loja["nome"])
    for nome, coletar in FONTES.items():
        opcoes = cfg.fontes.get(nome) or {}
        if nome == "instagram" or not opcoes.get("ativo", False):
            continue
        if opcoes.get("pulada"):
            log.info("%s: não é a vez de ler nesta rodada", nome)
            status.append({"fonte": nome, "ok": True, "coletados": 0, "pulada": True})
            continue
        if nome == "lojas" and opcoes.get("sites_do_cadastro", True):
            opcoes = {**opcoes, "urls": list(opcoes.get("urls") or []) + catalogo_lojas.sites_para_ler(catalogo)}
        _rodar(nome, coletar, cliente, opcoes, debug, anuncios, status)
    return anuncios, status, catalogo


def montar_dados(cfg: Config, anuncios: list[Anuncio], status: list[dict], agora: datetime, catalogo: list[dict] | None = None) -> dict:
    por_fonte = {}
    for a in anuncios:
        por_fonte[a.fonte] = por_fonte.get(a.fonte, 0) + 1
    return {
        "gerado_em": agora.isoformat(timespec="minutes"),
        "busca": {"preco_max": cfg.preco_max, "cidades": list(cfg.cidades)},
        "financiamento": cfg.financiamento,
        "favoritos": [f.nome for f in cfg.favoritos],
        "fontes": [{**s, "no_filtro": por_fonte.get(s["fonte"], 0)} for s in status],
        "anuncios": [a.para_dict() for a in anuncios],
        "lojas": catalogo_lojas.agregar(anuncios, catalogo or []),
    }


def executar(cfg: Config, saida: Path, anterior_origem: str | None, cliente, debug, agora: datetime,
             catalogo: list[dict] | None = None, base_modelos: dict | None = None) -> dict:
    anterior = historico.carregar_anterior(anterior_origem)
    brutos, status, catalogo = coletar_tudo(cfg, cliente, debug, catalogo)
    if not brutos and anterior.get("anuncios"):
        log.error("Nenhuma fonte trouxe anúncios; mantendo a lista anterior")
        dados = {**anterior, "fontes": [{**s, "no_filtro": 0} for s in status]}
    else:
        hoje = agora.date().isoformat()
        mesclados = historico.mesclar(filtros.aplicar(brutos, cfg), anterior, hoje)
        vistos_agora = {a.chave for a in brutos}  # vieram agora, mesmo que fora do filtro
        mantidos = filtros.aplicar(historico.recentes_nao_vistos(mesclados, anterior, hoje, vistos_agora), cfg)
        mesclados = mesclados + mantidos
        marcados = avisos.marcar(filtros.ordenar(mesclados, cfg), catalogo)
        avaliados = avaliacao.avaliar_todos(marcados, base_modelos or {}, agora.year)
        dados = montar_dados(cfg, avaliados, status, agora, catalogo)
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
    parser.add_argument("--lojas", default="lojas.yaml", help="cadastro de lojas")
    parser.add_argument("--modelos", default="modelos.yaml", help="confiabilidade e problemas por modelo")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    cfg = sem_fontes(carregar(args.config), args.pular)
    debug = _gravador_debug(Path(args.debug) if args.debug else None)
    catalogo = catalogo_lojas.carregar(args.lojas)
    try:
        dados = executar(cfg, Path(args.saida), args.anterior, Cliente(), debug, datetime.now(FUSO), catalogo,
                         avaliacao.carregar(args.modelos))
    except historico.HistoricoIndisponivel as erro:
        log.error("Site publicado fora do ar (%s); nada foi publicado para não apagar o histórico", erro)
        return 2
    log.info("%d anúncios no site", len(dados.get("anuncios") or []))
    return 0 if any(s["ok"] and not s.get("pulada") for s in dados["fontes"]) else 1


if __name__ == "__main__":
    sys.exit(main())
