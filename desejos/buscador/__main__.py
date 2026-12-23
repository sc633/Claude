"""Procura o melhor preço de cada desejo e gera o site.

Uso: python -m buscador --config desejos.yaml --saida _site [--anterior URL] [--debug dir]
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from . import buscape, comparar, historico
from .config import Config, Desejo, carregar
from .http import Cliente

log = logging.getLogger("buscador")
FUSO = ZoneInfo("America/Sao_Paulo")
PASTA_SITE = Path(__file__).resolve().parent.parent / "site"


def _gravador_debug(pasta: Path | None):
    def gravar(nome: str, conteudo: str) -> None:
        if pasta:
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / nome).write_text(conteudo, encoding="utf-8")

    return gravar


def coletar(desejo: Desejo, cfg: Config, cliente, debug, status: dict) -> list[buscape.Oferta] | None:
    """Ofertas do desejo na primeira fonte que responder. None se todas falharam."""
    for fonte in cfg.fontes:
        registro = status.setdefault(fonte, {"fonte": fonte, "ok": 0, "falhas": 0, "erro": ""})
        try:
            achadas = buscape.buscar(cliente, desejo.busca, fonte, debug)
        except Exception as erro:
            log.warning("%s falhou para '%s': %s", fonte, desejo.nome, erro)
            registro["falhas"] += 1
            registro["erro"] = str(erro)[:300]
            continue
        registro["ok"] += 1
        escolhidas = comparar.escolher(desejo, achadas, cfg.ofertas_por_desejo)
        log.info("%s: %d resultados, %d combinam com '%s'", fonte, len(achadas), len(escolhidas), desejo.nome)
        return escolhidas
    return None


REGRA_OFERTAS = "mesmo-produto"
LOJAS_POR_DOMINIO = {
    "mercadolivre": "Mercado Livre", "mercadolibre": "Mercado Livre", "amazon": "Amazon",
    "shopee": "Shopee", "magazineluiza": "Magazine Luiza", "magalu": "Magazine Luiza",
    "aliexpress": "AliExpress", "americanas": "Americanas", "casasbahia": "Casas Bahia",
    "kabum": "KaBuM", "shein": "Shein", "temu": "Temu", "netshoes": "Netshoes",
}


def loja_do_link(link: str) -> str:
    host = urlparse(link).hostname or ""
    return next((nome for chave, nome in LOJAS_POR_DOMINIO.items() if chave in host), host.removeprefix("www."))


def _principal_do_link(desejo: Desejo) -> dict | None:
    """Produto exclusivo: o preço principal é o do link do dono, quando ele informou."""
    if desejo.preco_link is None or not desejo.link:
        return None
    return {"nome": desejo.nome, "preco": desejo.preco_link, "loja": loja_do_link(desejo.link),
            "link": desejo.link, "foto": desejo.foto, "fonte": "link"}


def montar_desejo(desejo: Desejo, ofertas: list[buscape.Oferta] | None, antes: dict, hoje: str, agora: str) -> dict:
    if ofertas is None:  # busca falhou: mantém o que já sabíamos
        lista = antes.get("ofertas") or []
        atualizado = antes.get("atualizado_em") or ""
    else:
        lista = [o.para_dict() for o in ofertas]
        atualizado = agora
    # Só entram ofertas do mesmo produto (comparar.combina); o link do dono concorre com elas.
    do_link = _principal_do_link(desejo)
    candidatos = ([do_link] if do_link else []) + lista
    melhor = min(candidatos, key=lambda o: o["preco"]) if candidatos else None
    # Se a busca falhou, oferta antiga não vira ponto novo no histórico.
    preco = melhor["preco"] if melhor and (ofertas is not None or melhor is do_link) else None
    # Histórico de antes da regra "mesmo produto" (23/12/2026) misturava parecidos: recomeça.
    base = antes.get("historico") if antes.get("regra") == REGRA_OFERTAS else []
    foto = desejo.foto or next((o["foto"] for o in lista if o.get("foto")), "")
    hist = historico.atualizar(base or [], hoje, preco)
    return {
        "regra": REGRA_OFERTAS,
        "exclusivo": desejo.exclusivo,
        "loja_link": loja_do_link(desejo.link) if desejo.link else "",
        "grupo": desejo.grupo,
        "id": desejo.id,
        "nome": desejo.nome,
        "categoria": desejo.categoria,
        "link": desejo.link,
        "foto": foto,
        "quantidade": desejo.quantidade,
        "prioridade": desejo.prioridade,
        "preco_alvo": desejo.preco_alvo,
        "nota": desejo.nota,
        "comprado": desejo.comprado,
        "busca": desejo.busca,
        "busca_url": buscape.url_busca(desejo.busca),
        "ofertas": lista,
        "melhor": melhor,
        "historico": hist,
        "variacao": historico.variacao(hist),
        "menor_historico": historico.menor_de_todos(hist),
        "no_alvo": bool(melhor and desejo.preco_alvo is not None and melhor["preco"] <= desejo.preco_alvo),
        "atualizado_em": atualizado,
        "falhou": ofertas is None,
    }


def executar(cfg: Config, saida: Path, anterior_origem: str | None, cliente, debug, agora: datetime) -> dict:
    anteriores = historico.por_id(historico.carregar_anterior(anterior_origem))
    hoje, carimbo = agora.date().isoformat(), agora.isoformat(timespec="minutes")
    status: dict[str, dict] = {}
    desejos = []
    for desejo in cfg.desejos:
        antes = anteriores.get(desejo.id, {})
        ofertas = None if desejo.comprado else coletar(desejo, cfg, cliente, debug, status)
        desejos.append(montar_desejo(desejo, ofertas, antes, hoje, carimbo))
    dados = {
        "gerado_em": carimbo,
        "categorias": list(cfg.categorias),
        "fontes": [{**s, "ok": s["ok"] > 0} for s in status.values()],
        "desejos": desejos,
    }
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "desejos.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copytree(PASTA_SITE, saida, dirs_exist_ok=True)
    return dados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="desejos.yaml")
    parser.add_argument("--saida", default="_site")
    parser.add_argument("--anterior", help="URL ou caminho do desejos.json anterior")
    parser.add_argument("--debug", help="pasta para salvar páginas brutas")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    cfg = carregar(args.config)
    debug = _gravador_debug(Path(args.debug) if args.debug else None)
    try:
        dados = executar(cfg, Path(args.saida), args.anterior, Cliente(), debug, datetime.now(FUSO))
    except historico.HistoricoIndisponivel as erro:
        log.error("Site publicado fora do ar (%s); nada foi publicado para não apagar o histórico", erro)
        return 2
    abertos = [d for d in dados["desejos"] if not d["comprado"]]
    log.info("%d desejos, %d com preço", len(dados["desejos"]), sum(1 for d in abertos if d["melhor"]))
    if abertos and all(d["falhou"] for d in abertos):
        log.error("Nenhuma busca funcionou")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
