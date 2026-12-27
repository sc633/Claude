import json
from datetime import datetime
from zoneinfo import ZoneInfo

from buscador import __main__ as app
from buscador import filtros, historico
from buscador.config import de_dict
from buscador.modelos import Imovel
from conftest import config_base, ler

AGORA = datetime(2026, 12, 16, 7, 41, tzinfo=ZoneInfo("America/Sao_Paulo"))


def _imovel(**campos):
    base = {"fonte": "olx", "id": "1", "titulo": "Casa", "preco": 300000, "url": "u",
            "tipo": "casa", "cidade": "Sete Lagoas", "quartos": 3}
    return Imovel(**{**base, **campos})


def test_filtros_basicos(cfg):
    assert filtros.passa_filtros(_imovel(), cfg)
    assert not filtros.passa_filtros(_imovel(preco=600000), cfg)
    assert not filtros.passa_filtros(_imovel(preco=10000), cfg)
    assert not filtros.passa_filtros(_imovel(cidade="Belo Horizonte"), cfg)
    assert not filtros.passa_filtros(_imovel(tipo="comercial"), cfg)
    assert not filtros.passa_filtros(_imovel(titulo="Casa em LEILÃO"), cfg)
    assert not filtros.passa_filtros(_imovel(titulo="Aluga-se casa"), cfg)


def test_quartos_minimos_so_valem_quando_informados_e_para_moradia(cfg):
    assert not filtros.passa_filtros(_imovel(quartos=1), cfg)
    assert filtros.passa_filtros(_imovel(quartos=None), cfg)
    assert filtros.passa_filtros(_imovel(tipo="terreno", quartos=0), cfg)


def test_area_minima():
    cfg = config_base(area_min=100)
    assert not filtros.passa_filtros(_imovel(area=80), cfg)
    assert filtros.passa_filtros(_imovel(area=None), cfg)


def test_cidade_curinga_e_tipos_vazios_aceitam_tudo():
    cfg = config_base(cidades=["*"], tipos=[])
    assert filtros.passa_filtros(_imovel(cidade="Recife", tipo="outro"), cfg)


def test_favorito_segue_a_ordem_e_e_estrito(cfg):
    assert filtros.favorito_de(_imovel(), cfg.favoritos) == "Casa 3+"
    assert filtros.favorito_de(_imovel(quartos=None, bairro="Canaã"), cfg.favoritos) == "Canaã"
    assert filtros.favorito_de(_imovel(tipo="terreno", quartos=None), cfg.favoritos) == "Lote"
    assert filtros.favorito_de(_imovel(tipo="apartamento", quartos=2), cfg.favoritos) == ""


def test_favorito_com_area_e_preco():
    cfg = de_dict({"busca": {"preco_max": 1, "cidades": ["x"]},
                   "favoritos": [{"nome": "Grande barata", "area_min": 200, "preco_max": 300000}]})
    assert filtros.favorito_de(_imovel(area=250), cfg.favoritos) == "Grande barata"
    assert filtros.favorito_de(_imovel(area=250, preco=400000), cfg.favoritos) == ""
    assert filtros.favorito_de(_imovel(area=None), cfg.favoritos) == ""


def test_aplicar_remove_duplicados_e_ordenar_poe_favoritos_primeiro(cfg):
    lista = [_imovel(id="1", quartos=2, preco=200000), _imovel(id="2", preco=400000),
             _imovel(id="2", preco=400000), _imovel(id="3", preco=1)]
    aplicados = filtros.aplicar(lista, cfg)
    assert [i.id for i in aplicados] == ["1", "2"]
    assert [i.id for i in filtros.ordenar(aplicados, cfg)] == ["2", "1"]


def test_historico_marca_baixa_de_preco():
    anterior = {"anuncios": [{"chave": "olx:1", "preco": 350000, "primeiro_visto": "2026-12-01"}]}
    (imovel,) = historico.mesclar([_imovel()], anterior, "2026-12-16")
    assert imovel.preco_anterior == 350000 and imovel.primeiro_visto == "2026-12-01"
    assert imovel.ultimo_visto == "2026-12-16"


class ClienteRoteado:
    def get(self, url, **_):
        if "olx" in url:
            return ler("olx.html")
        if "glue-api" in url:
            raise RuntimeError("HTTP 403")
        return ler("imobiliaria.html")


def _cfg_completa():
    return de_dict({
        "busca": {"preco_max": 500000, "cidades": ["Sete Lagoas"], "tipos": ["casa", "apartamento"]},
        "favoritos": [{"nome": "Apto", "tipos": ["apartamento"]}, {"nome": "Casa", "tipos": ["casa"]}],
        "financiamento": {"entrada_pct": 20},
        "fontes": {
            "olx": {"ativo": True, "paginas": 1, "urls": ["https://www.olx.com.br/imoveis/x"]},
            "zap": {"ativo": True, "buscas": ["Sete Lagoas"]},
            "vivareal": {"ativo": False},
            "imobiliarias": {"ativo": True, "urls": ["https://imob.example/venda"]},
        },
    })


def test_executar_gera_site_e_isola_fonte_quebrada(tmp_path):
    dados = app.executar(_cfg_completa(), tmp_path, None, ClienteRoteado(), lambda *_: None, AGORA)
    assert [a["favorito"] for a in dados["anuncios"]] == ["Apto", "Apto", "Casa"]
    assert dados["anuncios"][0]["preco_m2"] == round(245000 / 68)
    status = {s["fonte"]: s for s in dados["fontes"]}
    assert status["olx"]["ok"] and status["olx"]["coletados"] == 3 and status["olx"]["no_filtro"] == 2
    assert not status["zap"]["ok"] and "403" in status["zap"]["erro"]
    assert "vivareal" not in status
    assert (tmp_path / "index.html").exists()
    salvo = json.loads((tmp_path / "anuncios.json").read_text())
    assert salvo["gerado_em"] == "2026-12-16T07:41-03:00" and salvo["busca"]["tipos"] == ["casa", "apartamento"]


def test_executar_mantem_lista_anterior_se_tudo_falhar(tmp_path):
    class Quebrado:
        def get(self, url, **_):
            raise RuntimeError("bloqueado")

    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"gerado_em": "x", "anuncios": [{"chave": "olx:1", "preco": 1}]}))
    dados = app.executar(_cfg_completa(), tmp_path / "site", str(anterior), Quebrado(), lambda *_: None, AGORA)
    assert dados["anuncios"] == [{"chave": "olx:1", "preco": 1}]
    assert all(not s["ok"] for s in dados["fontes"])


def test_mantem_recentes_que_nao_vieram_agora(tmp_path):
    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"anuncios": [
        {**_imovel(fonte="zap", id="9").para_dict(), "ultimo_visto": "2026-12-15"},
        {**_imovel(fonte="zap", id="8").para_dict(), "ultimo_visto": "2026-11-01"},
    ]}))
    dados = app.executar(_cfg_completa(), tmp_path / "s", str(anterior), ClienteRoteado(), lambda *_: None, AGORA)
    chaves = {a["chave"] for a in dados["anuncios"]}
    assert "zap:9" in chaves and "zap:8" not in chaves


def test_main_retorna_1_quando_nenhuma_fonte_funciona(tmp_path, monkeypatch):
    class Quebrado:
        def get(self, url, **_):
            raise RuntimeError("bloqueado")

    monkeypatch.setattr(app, "Cliente", Quebrado)
    cfg = tmp_path / "c.yaml"
    cfg.write_text("busca: {preco_max: 1000, cidades: [Sete Lagoas]}\n"
                   "fontes: {imobiliarias: {ativo: true, urls: [https://a.example]}}\n")
    debug = tmp_path / "dbg"
    assert app.main(["--config", str(cfg), "--saida", str(tmp_path / "s"), "--debug", str(debug)]) == 1
    app._gravador_debug(debug)("x.html", "oi")
    assert (debug / "x.html").read_text() == "oi"


def test_main_retorna_2_sem_publicar_se_historico_fora_do_ar(tmp_path, monkeypatch):
    def fora(_):
        raise historico.HistoricoIndisponivel("fora")

    monkeypatch.setattr(historico, "carregar_anterior", fora)
    cfg = tmp_path / "c.yaml"
    cfg.write_text("busca: {preco_max: 1000, cidades: [Sete Lagoas]}\n")
    assert app.main(["--config", str(cfg), "--saida", str(tmp_path / "s"), "--anterior", "https://x"]) == 2
    assert not (tmp_path / "s").exists()


def test_mesmo_imovel_em_varios_portais_vira_um_so(cfg):
    base = dict(tipo="casa", preco=320000, area=140, quartos=3, bairro="Canaã")
    olx_ = _imovel(fonte="olx", id="1", foto="https://olx/f.jpg", **base)
    zap = _imovel(fonte="zap", id="2", vendedor="Imob Lagoa", vagas=2, **{**base, "bairro": "CANAA"})
    viva = _imovel(fonte="vivareal", id="2", vendedor="Imob Lagoa", **base)
    (unico,) = filtros.juntar_repetidos([olx_, viva, zap])
    assert unico.fonte == "zap" and unico.vendedor == "Imob Lagoa"
    assert unico.foto == "https://olx/f.jpg" and unico.vagas == 2  # completado pelos outros


def test_sem_area_ou_bairro_nao_junta(cfg):
    a = _imovel(fonte="olx", id="1", area=None, bairro="Centro")
    b = _imovel(fonte="zap", id="1", area=None, bairro="Centro")
    c = _imovel(fonte="vivareal", id="9", area=200, bairro="")
    d = _imovel(fonte="olx", id="9", area=200, bairro="")
    assert len(filtros.juntar_repetidos([a, b, c, d])) == 4


def test_area_ou_preco_diferente_nao_junta():
    a = _imovel(fonte="olx", id="1", area=140, bairro="Centro")
    assert len(filtros.juntar_repetidos([a, a.com(fonte="zap", area=141), a.com(fonte="zap", id="2", preco=1)])) == 3


def test_executar_nao_mantem_copia_antiga_de_imovel_republicado(tmp_path):
    # O apartamento da OLX voltou com outro código: a cópia antiga não pode ficar junto.
    antigo = {**_imovel(fonte="olx", id="velho", titulo="Apartamento 2 qts Centro", tipo="apartamento",
                        preco=245000, area=68, quartos=2, bairro="Centro").para_dict(), "ultimo_visto": "2026-12-15"}
    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"anuncios": [antigo]}))
    dados = app.executar(_cfg_completa(), tmp_path / "s", str(anterior), ClienteRoteado(), lambda *_: None, AGORA)
    chaves = [a["chave"] for a in dados["anuncios"]]
    assert "olx:velho" not in chaves and "olx:7002" in chaves


def test_fonte_pulada_nao_e_visitada_e_mantem_os_anuncios_por_7_dias(tmp_path):
    class SemOlx(ClienteRoteado):
        def get(self, url, **k):
            assert "olx" not in url
            return super().get(url, **k)

    anterior = tmp_path / "anterior.json"
    anterior.write_text(json.dumps({"anuncios": [
        {**_imovel(id="6d").para_dict(), "ultimo_visto": "2026-12-10"},
        {**_imovel(id="8d").para_dict(), "ultimo_visto": "2026-12-08"}]}))
    cfg = app.sem_fontes(_cfg_completa(), ["olx"])
    dados = app.executar(cfg, tmp_path / "s", str(anterior), SemOlx(), lambda *_: None, AGORA)
    chaves = {a["chave"] for a in dados["anuncios"]}
    assert "olx:6d" in chaves and "olx:8d" not in chaves
    olx = next(f for f in dados["fontes"] if f["fonte"] == "olx")
    assert olx["ok"] and olx["pulada"] and olx["no_filtro"] == 1


def test_vizinhos_do_olinto_alvim_vem_depois_dele_e_antes_do_centro():
    from buscador.config import carregar
    from conftest import RAIZ

    favoritos = carregar(RAIZ / "config.yaml").favoritos
    nome = lambda bairro, tipo="casa": filtros.favorito_de(_imovel(bairro=bairro, tipo=tipo), favoritos)
    assert [f.nome for f in favoritos][:3] == ["Olinto Alvim", "Perto do Olinto Alvim", "Casa perto do centro"]
    assert nome("Olinto Alvin") == "Olinto Alvim"
    assert {nome(b) for b in ("Emilia", "FÁTIMA", "Boa Vista", "São João", "Braz Filizola")} == {"Perto do Olinto Alvim"}
    assert nome("Emília", "terreno") == nome("Emília", "apartamento") == "Perto do Olinto Alvim"
    assert nome("Progresso") == "Casa perto do centro"


def test_terreno_com_area_absurda_perde_a_area():
    # "Terreno mil metros" anunciado na OLX com 1.000.000 m².
    assert filtros.com_dados_plausiveis(_imovel(tipo="terreno", area=1_000_000)).area is None
    assert filtros.com_dados_plausiveis(_imovel(tipo="terreno", area=20_000)).area == 20_000
