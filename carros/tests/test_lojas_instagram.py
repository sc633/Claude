import json

import pytest

from buscador import catalogo_lojas, http
from buscador.fontes import instagram
from buscador.modelos import Anuncio
from conftest import RAIZ


def anuncio(vendedor, preco, i="1"):
    return Anuncio(fonte="webmotors", id=i, titulo="x", preco=preco, url="u", vendedor=vendedor, tipo_vendedor="loja")


def test_catalogo_do_projeto_carrega_dezenas_de_lojas():
    lojas = catalogo_lojas.carregar(RAIZ / "lojas.yaml")
    assert len(lojas) >= 25
    assert {l["tipo"] for l in lojas} == {"Concessionária", "Multimarcas"}
    assert any(l["instagram"] == "lagoa.chevrolet" for l in lojas)


def test_catalogo_inexistente_e_vazio(tmp_path):
    assert catalogo_lojas.carregar(tmp_path / "nada.yaml") == []


def test_agregar_casa_apelidos_e_soma_carros():
    catalogo = [{"nome": "Lagoa Chevrolet", "tipo": "Concessionária", "marcas": [], "apelidos": ["lagoa"],
                 "endereco": "", "telefone": "", "instagram": "", "facebook": "", "site": ""}]
    lojas = catalogo_lojas.agregar(
        [anuncio("LAGOA", 54500, "1"), anuncio("Lagoa", 40000, "2"), anuncio("POINT CAR", 34900, "3"), anuncio("", 1, "4")],
        catalogo,
    )
    por_nome = {l["nome"]: l for l in lojas}
    assert por_nome["Lagoa Chevrolet"]["carros"] == 2 and por_nome["Lagoa Chevrolet"]["preco_min"] == 40000
    assert por_nome["Point Car"]["carros"] == 1 and por_nome["Point Car"]["tipo"] == "Loja"
    assert lojas[0]["nome"] == "Lagoa Chevrolet"


@pytest.mark.parametrize("legenda,preco,km,ano", [
    ("Onix LT 2018/2019\n58.000 km\nR$ 54.900", 54900, 58000, 2019),
    ("HB20 1.0 2016 apenas 70 mil km por 42 mil", 42000, 70000, 2016),
    ("Sandero 2015, R$ 1.500 de entrada + parcelas. Valor R$ 38.900,00", 38900, None, 2015),
    ("Chegou novidade! Chama no direct", None, None, None),
])
def test_dados_da_legenda(legenda, preco, km, ano):
    post = {"id": "9", "caption": legenda, "permalink": "https://instagram.com/p/9", "media_type": "IMAGE", "media_url": "https://cdn/x.jpg"}
    a = instagram.converter(post, "Loja X")
    if preco is None:
        assert a is None
        return
    assert (a.preco, a.km, a.ano, a.vendedor, a.foto) == (preco, km, ano, "Loja X", "https://cdn/x.jpg")


def test_instagram_sem_token_nao_faz_nada(monkeypatch):
    monkeypatch.delenv("IG_TOKEN", raising=False)
    assert instagram.coletar(None, {"contas": [{"nome": "x", "instagram": "x"}]}, None) == []


def test_instagram_coleta_e_isola_conta_com_erro(monkeypatch):
    monkeypatch.setenv("IG_TOKEN", "SEGREDO123")
    monkeypatch.setenv("IG_USER_ID", "17841")
    resposta = json.dumps({"business_discovery": {"media": {"data": [
        {"id": "1", "caption": "Civic 2014 R$ 55.000", "permalink": "https://ig/p/1", "media_type": "VIDEO", "thumbnail_url": "https://cdn/t.jpg"},
    ]}}})

    class Cliente:
        urls = []

        def get(self, url, **_):
            self.urls.append(url)
            if "contaruim" in url:
                raise http.ErroHttp(http.sem_segredos(url))
            return resposta

    cliente = Cliente()
    contas = [{"nome": "Boa", "instagram": "contaboa"}, {"nome": "Ruim", "instagram": "contaruim"}]
    anuncios = instagram.coletar(cliente, {"contas": contas}, None)
    assert [(a.titulo, a.foto, a.vendedor) for a in anuncios] == [("Civic 2014 R$ 55.000", "https://cdn/t.jpg", "Boa")]
    assert "business_discovery.username(contaboa)" in cliente.urls[0]


def test_token_nunca_aparece_em_erro():
    assert "SEGREDO" not in http.sem_segredos("https://graph.facebook.com/v21.0/1?fields=x&access_token=SEGREDO123&b=2")
    cliente = http.Cliente(type("S", (), {"get": lambda *a, **k: (_ for _ in ()).throw(TimeoutError("x"))})(), pausa_s=0)
    with pytest.raises(http.ErroHttp) as erro:
        cliente.get("https://x/?access_token=SEGREDO123")
    assert "SEGREDO" not in str(erro.value)


@pytest.mark.parametrize("legenda, esperado", [
    ("Onix LT 2018 R$ 54.900", True),
    ("Fiat Strada 2020 completa", True),
    ("2015/2016 com 80.000 km, R$ 39.900", True),
    ("Camisa polo masculina R$ 89,90 tamanhos P M G", False),
    ("Calça jeans nova coleção, de 199 por 149 mil curtidas", False),
    ("Bom dia! Promoção de bermudas R$ 59", False),
])
def test_parece_carro(legenda, esperado):
    assert instagram.parece_carro(legenda) is esperado


def test_post_de_roupa_nao_vira_anuncio():
    post = {"id": "1", "caption": "Jaqueta de couro R$ 12.000 edição limitada", "permalink": "https://ig/p/1",
            "media_type": "IMAGE", "media_url": "https://cdn/x.jpg"}
    assert instagram.converter(post, "Loja") is None


def _resposta(legendas):
    return json.dumps({"business_discovery": {"media": {"data": [
        {"id": str(i), "caption": c, "permalink": f"https://ig/p/{i}", "media_type": "IMAGE", "media_url": "https://cdn/x.jpg"}
        for i, c in enumerate(legendas)
    ]}}})


def test_conta_que_nao_e_de_carro_e_ignorada_inteira():
    roupas = ["Camisa social R$ 129", "Bermuda R$ 79", "Tênis branco R$ 299", "Look do dia", "Promoção de jaquetas",
              "Gol 2012 R$ 25.000"]
    assert instagram.extrair(_resposta(roupas), "Loja de roupa") == []


def test_conta_de_carro_mantem_os_posts_de_carro():
    carros = ["Civic 2014 R$ 55.000", "HB20 2016 R$ 42.000", "Feliz Natal a todos!", "Sandero 2015 R$ 38.900"]
    assert [a.titulo for a in instagram.extrair(_resposta(carros), "Loja")] == [
        "Civic 2014 R$ 55.000", "HB20 2016 R$ 42.000", "Sandero 2015 R$ 38.900"]


def test_perfil_le_bio_e_site():
    resposta = json.dumps({"business_discovery": {
        "biography": "Seminovos com garantia. Financiamos!", "website": "bonamotors.com.br", "followers_count": 1200}})
    p = instagram.perfil(resposta)
    assert p == {"bio": "Seminovos com garantia. Financiamos!", "site": "https://bonamotors.com.br",
                 "seguidores": 1200, "de_carro": True}


def test_perfil_de_roupa_nao_e_de_carro():
    p = instagram.perfil(json.dumps({"business_discovery": {"biography": "Moda masculina | camisas e calças"}}))
    assert p["de_carro"] is False and p["site"] == ""


def test_perfil_descarta_site_com_esquema_estranho():
    p = instagram.perfil(json.dumps({"business_discovery": {"biography": "carros", "website": "javascript:alert(1)"}}))
    assert p["site"] == ""


def test_catalogo_ganha_site_da_bio_e_lista_sites_para_ler():
    catalogo = [
        {"nome": "Bona Motors", "instagram": "bona.motors", "site": ""},
        {"nome": "Com site", "instagram": "", "site": "https://loja.com.br"},
        {"nome": "Roupas", "instagram": "roupas", "site": ""},
    ]
    perfis = {"bona.motors": {"site": "https://bona.com.br", "bio": "Seminovos", "seguidores": 10, "de_carro": True},
              "roupas": {"site": "https://roupas.com", "bio": "Moda", "seguidores": 5, "de_carro": False}}
    novo = catalogo_lojas.com_perfis(catalogo, perfis)
    assert novo[0]["site"] == "https://bona.com.br" and novo[0]["bio"] == "Seminovos"
    assert novo[2]["fora_do_ramo"] is True
    assert catalogo[0]["site"] == ""  # não altera o original
    assert [u["vendedor"] for u in catalogo_lojas.sites_para_ler(novo)] == ["Bona Motors", "Com site"]


def test_token_com_quebra_de_linha_e_limpo(monkeypatch):
    monkeypatch.setenv("IG_TOKEN", " EAAtoken\n")
    monkeypatch.setenv("IG_USER_ID", "17841 \n")
    urls = []

    class Cliente:
        def get(self, url, **_):
            urls.append(url)
            return json.dumps({"business_discovery": {}})

    instagram.coletar(Cliente(), {"contas": [{"nome": "x", "instagram": "x"}]}, None)
    assert urls[0].startswith("https://graph.facebook.com/v27.0/17841?") and urls[0].endswith("access_token=EAAtoken")


def test_perfil_de_loja_na_olx_nao_e_visitado():
    from buscador.fontes import lojas

    class Cliente:
        urls = []

        def get(self, url, **_):
            Cliente.urls.append(url)
            return "<html></html>"

    urls = [{"url": "https://www.olx.com.br/perfil/loja-x"}, {"url": "https://loja.example/"}]
    assert lojas.coletar(Cliente(), {"urls": urls}, lambda *_: None) == []
    assert Cliente.urls == ["https://loja.example/"]
