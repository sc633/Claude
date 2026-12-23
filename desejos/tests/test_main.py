import json
from datetime import datetime
from zoneinfo import ZoneInfo

from conftest import ClienteFalso as _ClienteFalso, ler


def ClienteFalso(respostas):  # noqa: N802 - páginas extras (página 2, lojas) vêm vazias
    return _ClienteFalso(respostas, padrao="<html></html>")

from buscador.__main__ import executar
from buscador.config import de_dict
from buscador.http import ErroHttp

AGORA = datetime(2026, 12, 21, 18, 41, tzinfo=ZoneInfo("America/Sao_Paulo"))
CFG = {
    "fontes": ["buscape", "zoom"],
    "desejos": [
        {"nome": "Kit formas picolé", "categoria": "Casa e cozinha", "busca": "forma silicone picole palitos",
         "precisa": ["picole"], "sem": ["air fryer"], "preco_alvo": 100,
         "link": "https://www.mercadolivre.com.br/kit/up/MLBU1"},
        {"nome": "Panela velha", "comprado": True},
    ],
}


def rodar(tmp_path, respostas, anterior=None):
    origem = None
    if anterior is not None:
        origem = tmp_path / "anterior.json"
        origem.write_text(json.dumps(anterior), encoding="utf-8")
    cliente = ClienteFalso(respostas)
    dados = executar(de_dict(CFG), tmp_path / "site", str(origem) if origem else None, cliente, None, AGORA)
    return dados, cliente


def test_gera_json_e_copia_o_site(tmp_path):
    dados, cliente = rodar(tmp_path, [ler("buscape_picole.html")])
    assert not any("panela" in u for u in cliente.urls)  # comprado não é buscado
    kit = dados["desejos"][0]
    assert kit["melhor"]["preco"] == min(o["preco"] for o in kit["ofertas"])
    assert kit["foto"].startswith("https://")
    assert kit["no_alvo"] is True
    assert kit["historico"] == [{"data": "2026-12-21", "preco": kit["melhor"]["preco"]}]
    assert (tmp_path / "site" / "index.html").exists()
    salvo = json.loads((tmp_path / "site" / "desejos.json").read_text(encoding="utf-8"))
    assert salvo["desejos"][1]["comprado"] is True


def test_buscape_falhou_usa_zoom(tmp_path):
    dados, cliente = rodar(tmp_path, [ErroHttp("403"), ler("buscape_picole.html")])
    assert "zoom.com.br" in cliente.urls[1]
    assert dados["desejos"][0]["ofertas"][0]["fonte"] == "zoom"
    assert {f["fonte"]: f["ok"] for f in dados["fontes"]} == {"buscape": False, "zoom": True}


def test_tudo_falhou_mantem_ofertas_e_historico_anteriores(tmp_path):
    antes = {"desejos": [{"id": "kit-formas-picole", "ofertas": [{"preco": 30.0, "foto": "https://f"}],
                          "historico": [{"data": "2026-12-20", "preco": 30.0}], "foto": "https://f", "regra": "mesmo-produto",
                          "atualizado_em": "2026-12-20T18:41-03:00"}]}
    dados, _ = rodar(tmp_path, [ErroHttp("a"), ErroHttp("b")], antes)
    kit = dados["desejos"][0]
    assert kit["falhou"] is True
    assert kit["melhor"]["preco"] == 30.0
    assert kit["historico"] == [{"data": "2026-12-20", "preco": 30.0}]
    assert kit["atualizado_em"].startswith("2026-12-20")


def test_variacao_com_dia_anterior(tmp_path):
    antes = {"desejos": [{"id": "kit-formas-picole", "regra": "mesmo-produto", "historico": [{"data": "2026-12-20", "preco": 99.0}]}]}
    dados, _ = rodar(tmp_path, [ler("buscape_picole.html")], antes)
    kit = dados["desejos"][0]
    assert kit["variacao"] == round(kit["melhor"]["preco"] - 99.0, 2)


def test_main_pela_linha_de_comando(tmp_path, monkeypatch):
    import buscador.__main__ as principal

    cfg = tmp_path / "desejos.yaml"
    cfg.write_text("desejos:\n  - nome: Kit formas picolé\n    busca: forma silicone picole palitos\n", encoding="utf-8")
    monkeypatch.setattr(principal, "Cliente", lambda: ClienteFalso([ler("buscape_picole.html")]))
    assert principal.main(["--config", str(cfg), "--saida", str(tmp_path / "s"), "--debug", str(tmp_path / "dbg")]) == 0
    assert (tmp_path / "s" / "desejos.json").exists()
    assert list((tmp_path / "dbg").iterdir())


def test_main_devolve_1_quando_nenhuma_busca_funciona(tmp_path, monkeypatch):
    import buscador.__main__ as principal

    cfg = tmp_path / "desejos.yaml"
    cfg.write_text("desejos:\n  - nome: Fone\n", encoding="utf-8")
    monkeypatch.setattr(principal, "Cliente", lambda: ClienteFalso([ErroHttp("x")]))
    assert principal.main(["--config", str(cfg), "--saida", str(tmp_path / "s")]) == 1


def test_main_devolve_2_quando_historico_esta_fora_do_ar(tmp_path, monkeypatch):
    import buscador.__main__ as principal
    from buscador import historico

    cfg = tmp_path / "desejos.yaml"
    cfg.write_text("desejos: []\n", encoding="utf-8")

    def fora(_origem):
        raise historico.HistoricoIndisponivel("caiu")

    monkeypatch.setattr(principal.historico, "carregar_anterior", fora)
    monkeypatch.setattr(principal, "Cliente", lambda: ClienteFalso([]))
    assert principal.main(["--config", str(cfg), "--saida", str(tmp_path / "s"), "--anterior", "https://x"]) == 2


def _so_kit(**campos):
    kit = {**CFG["desejos"][0], "nome": "Kit 5 formas picolé 250 palitos", "exclusivo": True, **campos}
    return de_dict({"fontes": ["buscape"], "desejos": [kit]})


def test_produto_do_link_sem_igual_nas_lojas_fica_so_com_o_link(tmp_path):
    cliente = ClienteFalso([ler("buscape_picole.html")])
    dados = executar(_so_kit(preco_link=59.9), tmp_path / "s", None, cliente, None, AGORA)
    kit = dados["desejos"][0]
    assert kit["ofertas"] == []  # formas avulsas não são o kit de 5 com 250 palitos
    assert kit["melhor"] == {"nome": "Kit 5 formas picolé 250 palitos", "preco": 59.9, "loja": "Mercado Livre",
                             "link": "https://www.mercadolivre.com.br/kit/up/MLBU1", "foto": "", "fonte": "link",
                             "unidades": None, "preco_unidade": None}
    assert kit["foto"] == ""
    assert kit["historico"] == [{"data": "2026-12-21", "preco": 59.9}]
    assert kit["loja_link"] == "Mercado Livre" and kit["regra"] == "mesmo-produto"


def test_mesmo_produto_mais_barato_em_outra_loja_vira_o_melhor(tmp_path):
    cfg = de_dict({"desejos": [{"nome": "Forma picolé silicone", "busca": "forma silicone picole palitos",
                                "precisa": ["picole"], "sem": ["air fryer"], "preco_link": 999,
                                "link": "https://www.mercadolivre.com.br/x"}]})
    dados = executar(cfg, tmp_path / "s", None, ClienteFalso([ler("buscape_picole.html")]), None, AGORA)
    d = dados["desejos"][0]
    assert d["ofertas"] and d["melhor"]["fonte"] == "buscape"
    assert d["melhor"]["preco"] == min(o["preco"] for o in d["ofertas"])


def test_sem_preco_no_link_e_sem_igual_fica_sem_preco(tmp_path):
    dados = executar(_so_kit(), tmp_path / "s", None, ClienteFalso([ler("buscape_picole.html")]), None, AGORA)
    kit = dados["desejos"][0]
    assert kit["melhor"] is None and kit["historico"] == [] and kit["no_alvo"] is False


def test_historico_da_regra_antiga_recomeca(tmp_path):
    antes = {"desejos": [{"id": "kit-5-formas-picole-250-palitos", "historico": [{"data": "2026-12-20", "preco": 17.99}]}]}
    origem = tmp_path / "a.json"
    origem.write_text(json.dumps(antes), encoding="utf-8")
    dados = executar(_so_kit(preco_link=59.9), tmp_path / "s", str(origem),
                     ClienteFalso([ler("buscape_picole.html")]), None, AGORA)
    assert dados["desejos"][0]["historico"] == [{"data": "2026-12-21", "preco": 59.9}]


def test_loja_do_link_desconhecida_usa_o_dominio():
    from buscador.__main__ import loja_do_link

    assert loja_do_link("https://www.lojinha.com.br/p/1") == "lojinha.com.br"
    assert loja_do_link("https://produto.mercadolivre.com.br/MLB-1") == "Mercado Livre"


def test_varias_fontes_e_buscas_extras_juntam_lojas(tmp_path):
    cfg = de_dict({"fontes": ["buscape", "kabum"], "desejos": [
        {"nome": "Relógio Garmin Forerunner 165", "busca": "garmin forerunner 165", "precisa": ["garmin"],
         "mais_buscas": ["forerunner 165"]}]})
    vazio = "<html></html>"
    respostas = [vazio, vazio, ler("kabum_garmin165.json"),   # busca principal: 2 páginas + KaBuM
                 vazio, vazio, ErroHttp("kabum caiu")]           # busca extra
    cliente = ClienteFalso(respostas)
    dados = executar(cfg, tmp_path / "s", None, cliente, None, AGORA)
    d = dados["desejos"][0]
    assert any("q=forerunner+165" in u for u in cliente.urls)
    assert d["melhor"]["fonte"] == "kabum" and d["melhor"]["preco"] == 1880.48
    assert {f["fonte"]: f["ok"] for f in dados["fontes"]} == {"buscape": True, "kabum": True}


def test_preco_por_unidade_vai_para_o_site(tmp_path):
    cfg = de_dict({"desejos": [{"nome": "Forma de picolé", "busca": "forma silicone picole palitos",
                                "precisa": ["picole"], "parecidos": True, "conta": ["cavidades", "cavas"],
                                "unidade_nome": "picolé"}]})
    dados = executar(cfg, tmp_path / "s", None, ClienteFalso([ler("buscape_picole.html"), "<html></html>"]), None, AGORA)
    d = dados["desejos"][0]
    assert d["parecidos"] is True and d["unidade_nome"] == "picolé"
    com_unidade = [o for o in d["ofertas"] if o["unidades"]]
    assert com_unidade and all(o["preco_unidade"] == round(o["preco"] / o["unidades"], 2) for o in com_unidade)
    assert d["melhor"] == min(com_unidade, key=lambda o: o["preco_unidade"])
