import pytest

from buscador.fontes import lojas, olx, webmotors
from conftest import ler


class ClienteFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.urls = []

    def get(self, url, **_):
        self.urls.append(url)
        return self.respostas.pop(0)


def test_webmotors_extrai_anuncios_validos():
    anuncios, total = webmotors.extrair(ler("webmotors.json"))
    assert total == 3
    assert [a.id for a in anuncios] == ["111", "222"]
    civic = anuncios[0]
    assert civic.preco == 58900 and civic.ano == 2015 and civic.km == 98000
    assert civic.cidade == "Sete Lagoas" and civic.estado == "MG"
    assert civic.tipo_vendedor == "loja" and civic.vendedor == "Auto Lagoas"
    assert civic.url == "https://www.webmotors.com.br/comprar/honda/civic/2-0-lxr-16v-flex-4p-automatico/4-portas/2014-2015/111"
    assert civic.foto.endswith("/2024/abc.jpg")
    assert anuncios[1].titulo == "VOLKSWAGEN GOL 1.0 MI" and anuncios[1].tipo_vendedor == "particular"


def test_webmotors_url_api_codifica_busca():
    url = webmotors.url_api("https://www.webmotors.com.br/carros/mg?precoate=60000", 2)
    assert "url=https%3A%2F%2Fwww.webmotors.com.br%2Fcarros%2Fmg%3Fprecoate%3D60000" in url
    assert "actualPage=2" in url


def test_webmotors_coletar_para_quando_atinge_total():
    cliente = ClienteFalso([ler("webmotors.json")])
    salvos = {}
    anuncios = webmotors.coletar(cliente, {"urls": ["https://w/busca"], "paginas": 5}, salvos.__setitem__)
    assert len(anuncios) == 2 and len(cliente.urls) == 1
    assert "webmotors-u1-p1.json" in salvos


def test_olx_extrai_next_data_e_ignora_banners():
    anuncios = olx.extrair(ler("olx.html"))
    assert [a.id for a in anuncios] == ["9001", "9002"]
    sandero = anuncios[0]
    assert sandero.preco == 42500 and sandero.ano == 2016 and sandero.km == 85000
    assert sandero.cidade == "Sete Lagoas" and sandero.estado == "MG"
    assert sandero.marca == "RENAULT" and sandero.tipo_vendedor == "particular"
    assert sandero.foto == "https://img.olx.com.br/9001.jpg"
    assert anuncios[1].cidade == "Sete Lagoas" and anuncios[1].tipo_vendedor == "loja"


def test_olx_pagina_sem_next_data_gera_erro_claro():
    with pytest.raises(olx.PaginaInesperada):
        olx.extrair("<html>captcha</html>")


def test_olx_url_pagina_substitui_parametro_o():
    base = "https://www.olx.com.br/x/sete-lagoas?pe=60000&o=3"
    assert olx.url_pagina(base, 1) == "https://www.olx.com.br/x/sete-lagoas?pe=60000"
    assert olx.url_pagina(base, 2) == "https://www.olx.com.br/x/sete-lagoas?pe=60000&o=2"


def test_olx_coletar_para_em_pagina_repetida():
    cliente = ClienteFalso([ler("olx.html"), ler("olx.html")])
    anuncios = olx.coletar(cliente, {"urls": ["https://olx/busca"], "paginas": 5}, lambda *_: None)
    assert len(anuncios) == 2 and len(cliente.urls) == 2


def test_lojas_le_json_ld_de_item_list():
    anuncios = lojas.extrair(ler("loja.html"), "https://www.loja.example/estoque", "Sete Lagoas")
    assert len(anuncios) == 1
    fusion = anuncios[0]
    assert fusion.titulo == "Ford Fusion SEL 2.5 2012" and fusion.preco == 55900
    assert fusion.url == "https://www.loja.example/veiculo/fusion-1"
    assert fusion.ano == 2012 and fusion.km == 110000 and fusion.marca == "Ford"
    assert fusion.vendedor == "loja.example" and fusion.cidade == "Sete Lagoas"
    assert fusion.foto == "https://loja.example/f1.jpg"


def test_lojas_coletar_aceita_url_simples_ou_com_cidade():
    cliente = ClienteFalso([ler("loja.html"), ler("loja.html")])
    urls = ["https://a.example/e", {"url": "https://b.example/e", "cidade": "Prudente de Morais"}]
    anuncios = lojas.coletar(cliente, {"urls": urls}, lambda *_: None)
    assert [a.cidade for a in anuncios] == ["Sete Lagoas", "Prudente de Morais"]


def test_olx_formato_novo_rsc_em_pedacos():
    anuncios = olx.extrair(ler("olx_rsc.html"))
    assert len(anuncios) == 1
    prisma = anuncios[0]
    assert prisma.id == "1551688310" and prisma.preco == 44900
    assert prisma.cidade == "Sete Lagoas" and prisma.estado == "MG"
    assert prisma.km == 92000 and prisma.ano == 2014 and prisma.tipo_vendedor == "loja"


def test_olx_rsc_sem_lista_de_ads_gera_erro():
    with pytest.raises(olx.PaginaInesperada):
        olx.extrair('<script>self.__next_f.push([1,"0:{}"])</script>')


def test_webmotors_corrige_barra_invertida_na_foto():
    item = {"UniqueId": 1, "Specification": {}, "Prices": {"Price": 30000},
            "Media": {"Photos": [{"PhotoPath": "2026\\202612\\x.jpg"}]}}
    assert webmotors.converter(item).foto.endswith("/2026/202612/x.jpg")


def test_olx_mantem_paginas_ja_coletadas_quando_uma_falha():
    from buscador.http import ErroHttp

    class Falha(ClienteFalso):
        def get(self, url, **_):
            if "o=2" in url:
                raise ErroHttp("HTTP 403")
            return super().get(url)

    anuncios = olx.coletar(Falha([ler("olx.html")]), {"urls": ["https://olx/b"], "paginas": 5}, lambda *_: None)
    assert len(anuncios) == 2


def test_olx_primeira_pagina_falhando_propaga_erro():
    from buscador.http import ErroHttp

    class Falha:
        def get(self, url, **_):
            raise ErroHttp("HTTP 403")

    with pytest.raises(ErroHttp):
        olx.coletar(Falha(), {"urls": ["https://olx/b"]}, lambda *_: None)


def test_olx_url_com_paginas_proprias():
    cliente = ClienteFalso([ler("olx.html")] * 5)
    olx.coletar(cliente, {"urls": [{"url": "https://olx/vizinha", "paginas": 1}], "paginas": 5}, lambda *_: None)
    assert len(cliente.urls) == 1


def test_autocerto_le_cartoes_do_estoque():
    from buscador.fontes import autocerto
    anuncios = autocerto.extrair(ler("autocerto.html"), "https://lmveiculos.com.br/Veiculos", "LM Veículos")
    assert anuncios
    a = anuncios[0]
    assert a.vendedor == "LM Veículos" and a.preco > 10000 and a.ano and a.km and a.foto.startswith("https://")
    assert a.url.startswith("https://lmveiculos.com.br/Veiculo/") and a.id.startswith("autocerto-")


def test_site_autocerto_sem_json_ld_vai_para_pagina_de_estoque():
    from buscador.fontes import lojas
    pedidas = []

    class C:
        def get(self, url, **_):
            pedidas.append(url)
            return ler("autocerto.html") if url.endswith("/Veiculos") else "<html><img src='https://www.autocerto.com/x.png'></html>"

    anuncios = lojas.coletar(C(), {"urls": [{"url": "https://lmveiculos.com.br/", "vendedor": "LM Veículos"}]}, lambda *_: None)
    assert pedidas == ["https://lmveiculos.com.br/", "https://lmveiculos.com.br/Veiculos"]
    assert anuncios and all(a.vendedor == "LM Veículos" for a in anuncios)


def test_autocerto_ignora_moto():
    from buscador.fontes import autocerto
    bloco = ('<div class="result-item"><a href="/Veiculo/cg/1/detalhes"></a><strong class="vehicle-brand-model">CG 125 FAN ES</strong>'
             '<small class="vehicle-brand-name">HONDA</small><div class="price"><small>R$ </small>12.900,00</div>')
    assert autocerto.extrair(bloco, "https://x/Veiculos", "L") == []


def test_autocerto_em_subpasta_tenta_estoque_da_pasta_primeiro():
    from buscador.fontes import lojas
    pedidas = []

    class C:
        def get(self, url, **_):
            pedidas.append(url)
            if url.endswith("/setelagoas/Veiculos"):
                return ler("autocerto.html")
            return "<html><img src='https://www.autocerto.com/x.png'></html>"

    anuncios = lojas.coletar(C(), {"urls": [{"url": "https://carmo.example/setelagoas/", "vendedor": "Carmo"}]}, lambda *_: None)
    assert pedidas[1] == "https://carmo.example/setelagoas/Veiculos" and anuncios


def test_mobiauto_le_estoque_e_ignora_patrocinados():
    from buscador.fontes import mobiauto
    anuncios = mobiauto.extrair(ler("mobiauto.html"), "LM Veículos")
    assert len(anuncios) == 2
    a = anuncios[0]
    assert a.fonte == "mobiauto" and a.id.startswith("mobiauto-") and a.vendedor == "LM Veículos" and a.cidade == "Sete Lagoas"
    assert a.preco > 0 and a.ano and a.foto.startswith("https://image1.mobiauto.com.br/")
    assert a.url.startswith("https://www.mobiauto.com.br/comprar/carros/mg-sete-lagoas/") and "/detalhes/" in a.url


def test_lojas_usa_leitor_do_mobiauto():
    from buscador.fontes import lojas

    class C:
        def get(self, url, **_):
            return ler("mobiauto.html")

    anuncios = lojas.coletar(C(), {"urls": [{"url": "https://www.mobiauto.com.br/comprar/estoque/x-1", "vendedor": "X"}]}, lambda *_: None)
    assert len(anuncios) == 2 and anuncios[0].vendedor == "X"


def test_mobiauto_busca_por_cidade_pagina_com_barra_pagina():
    from buscador.fontes import mobiauto
    pedidas = []

    class C:
        def get(self, url, **_):
            pedidas.append(url)
            return ler("mobiauto.html")  # mesma página: para na 2ª por não ter novidade

    anuncios = mobiauto.coletar(C(), {"urls": ["https://www.mobiauto.com.br/comprar/carros/mg-sete-lagoas"], "paginas": 5},
                                lambda *_: None)
    assert pedidas == ["https://www.mobiauto.com.br/comprar/carros/mg-sete-lagoas",
                       "https://www.mobiauto.com.br/comprar/carros/mg-sete-lagoas/pagina-2"]
    assert len(anuncios) == 2
