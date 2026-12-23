import json
from datetime import datetime
from zoneinfo import ZoneInfo

from buscador import __main__ as app
from buscador.config import de_dict
from conftest import ler

AGORA = datetime(2026, 12, 14, 7, 17, tzinfo=ZoneInfo("America/Sao_Paulo"))


class ClienteRoteado:
    def get(self, url, **_):
        if "webmotors" in url:
            return ler("webmotors.json")
        if "olx" in url:
            raise RuntimeError("HTTP 403")
        return ler("loja.html")


def _cfg():
    return de_dict({
        "busca": {"preco_max": 60000, "cidades": ["Sete Lagoas"]},
        "favoritos": [{"nome": "Fusion"}, {"nome": "Civic"}],
        "financiamento": {"entrada": 25000},
        "fontes": {
            "webmotors": {"ativo": True, "paginas": 1, "urls": ["https://www.webmotors.com.br/carros/x"]},
            "olx": {"ativo": True, "urls": ["https://www.olx.com.br/x"]},
            "lojas": {"ativo": True, "urls": ["https://loja.example/estoque"]},
        },
    })


def test_executar_gera_site_e_isola_fonte_quebrada(tmp_path):
    dados = app.executar(_cfg(), tmp_path, None, ClienteRoteado(), lambda *_: None, AGORA)
    assert [a["favorito"] for a in dados["anuncios"]] == ["Fusion", "Civic"]
    status = {s["fonte"]: s for s in dados["fontes"]}
    assert status["webmotors"]["ok"] and status["webmotors"]["coletados"] == 2
    assert not status["olx"]["ok"] and "403" in status["olx"]["erro"]
    assert (tmp_path / "index.html").exists()
    salvo = json.loads((tmp_path / "anuncios.json").read_text())
    assert salvo["gerado_em"] == "2026-12-14T07:17-03:00"
    assert salvo["anuncios"][0]["primeiro_visto"] == "2026-12-14"


def test_executar_mantem_lista_anterior_se_tudo_falhar(tmp_path):
    class Quebrado:
        def get(self, url, **_):
            raise RuntimeError("bloqueado")

    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"gerado_em": "x", "anuncios": [{"chave": "olx:1", "preco": 1}]}))
    dados = app.executar(_cfg(), tmp_path / "site", str(anterior), Quebrado(), lambda *_: None, AGORA)
    assert dados["anuncios"] == [{"chave": "olx:1", "preco": 1}]
    assert all(not s["ok"] for s in dados["fontes"])


def test_main_retorna_erro_quando_nenhuma_fonte_funciona(tmp_path, monkeypatch):
    class Quebrado:
        def get(self, url, **_):
            raise RuntimeError("bloqueado")

    monkeypatch.setattr(app, "Cliente", Quebrado)
    cfg = tmp_path / "c.yaml"
    cfg.write_text("busca: {preco_max: 60000, cidades: [Sete Lagoas]}\nfontes: {lojas: {ativo: true, urls: [https://a.example]}}\n")
    debug = tmp_path / "dbg"
    assert app.main(["--config", str(cfg), "--saida", str(tmp_path / "s"), "--debug", str(debug)]) == 1
    gravar = app._gravador_debug(debug)
    gravar("x.html", "oi")
    assert (debug / "x.html").read_text() == "oi"


def test_mantem_anuncios_recentes_que_nao_vieram_agora(tmp_path):
    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"anuncios": [
        {"chave": "olx:9", "fonte": "olx", "id": "9", "titulo": "Bravo Essence", "preco": 40000,
         "url": "https://x/9", "cidade": "Sete Lagoas", "primeiro_visto": "2026-12-10", "ultimo_visto": "2026-12-12"},
        {"chave": "webmotors:1", "fonte": "webmotors", "id": "1", "titulo": "Velho", "preco": 30000,
         "url": "https://x/1", "cidade": "Sete Lagoas", "primeiro_visto": "2026-11-01", "ultimo_visto": "2026-11-20"},
    ]}))
    dados = app.executar(_cfg(), tmp_path / "s", str(anterior), ClienteRoteado(), lambda *_: None, AGORA)
    chaves = {a["chave"]: a for a in dados["anuncios"]}
    assert chaves["olx:9"]["primeiro_visto"] == "2026-12-10"
    assert chaves["olx:9"]["ultimo_visto"] == "2026-12-12"
    assert "webmotors:1" not in chaves  # não visto há mais de 7 dias: saiu do site


def test_site_da_bio_do_instagram_e_lido_e_vai_para_a_aba_lojas(monkeypatch, tmp_path):
    monkeypatch.setenv("IG_TOKEN", "T")
    monkeypatch.setenv("IG_USER_ID", "1")
    lidas = []

    class Cliente:
        def get(self, url, **_):
            lidas.append(url)
            if "graph.facebook.com" in url:
                return json.dumps({"business_discovery": {"biography": "Seminovos", "website": "https://bona.example"}})
            if "bona.example" in url:
                return ler("loja.html")
            raise RuntimeError("fora")

    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}, "favoritos": [], "financiamento": {},
                   "fontes": {"lojas": {"ativo": True, "urls": []}, "instagram": {"ativo": True}}})
    catalogo = [{"nome": "Bona Motors", "instagram": "bona.motors", "site": "", "tipo": "Multimarcas",
                 "marcas": [], "apelidos": [], "endereco": "", "telefone": "", "facebook": ""}]
    dados = app.executar(cfg, tmp_path, None, Cliente(), lambda *_: None, AGORA, catalogo)
    assert "https://bona.example" in lidas
    bona = next(l for l in dados["lojas"] if l["nome"] == "Bona Motors")
    assert bona["site"] == "https://bona.example" and bona["bio"] == "Seminovos"
    assert bona["carros"] > 0


def test_fonte_pulada_nao_e_visitada_e_o_anuncio_fica_7_dias(tmp_path):
    class SemOlx(ClienteRoteado):
        def get(self, url, **k):
            assert "olx" not in url
            return super().get(url, **k)

    base = {"fonte": "olx", "titulo": "Gol", "preco": 30000, "url": "https://x/1", "cidade": "Sete Lagoas"}
    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"anuncios": [
        {**base, "chave": "olx:6", "id": "6", "ultimo_visto": "2026-12-08"},
        {**base, "chave": "olx:8", "id": "8", "ultimo_visto": "2026-12-06"}]}))
    cfg = app.sem_fontes(_cfg(), ["olx"])
    dados = app.executar(cfg, tmp_path / "s", str(anterior), SemOlx(), lambda *_: None, AGORA)
    chaves = {a["chave"] for a in dados["anuncios"]}
    assert "olx:6" in chaves and "olx:8" not in chaves
    assert next(f for f in dados["fontes"] if f["fonte"] == "olx")["pulada"]
