import pytest

from buscador.fontes import FONTES, grupozap, imobiliarias, olx
from buscador.http import ErroHttp
from conftest import ClienteFalso, ler


def _nada(*_):
    return None


# ---------- OLX ----------

def test_olx_extrai_imoveis_e_ignora_banner():
    casa, apto, chacara = olx.extrair(ler("olx.html"))
    assert casa.id == "7001" and casa.preco == 320000 and casa.tipo == "casa"
    assert (casa.cidade, casa.estado, casa.bairro) == ("Sete Lagoas", "MG", "Canaã")
    assert (casa.area, casa.quartos, casa.banheiros, casa.vagas, casa.iptu) == (140, 3, 2, 2, 80)
    assert casa.tipo_vendedor == "particular" and casa.foto == "https://img.olx.com.br/7001.jpg"
    assert apto.tipo == "apartamento" and apto.tipo_vendedor == "imobiliaria"
    assert (apto.cidade, apto.estado, apto.bairro) == ("Sete Lagoas", "MG", "Centro")
    assert apto.condominio == 350 and apto.area == 68 and apto.foto.endswith("7002t.jpg")
    assert chacara.tipo == "rural" and chacara.area == 2000 and chacara.cidade == "Funilândia"


def test_olx_categoria_terrenos_sem_pista_no_titulo_vira_terreno():
    ad = {"listId": 1, "subject": "Oportunidade", "price": 90000, "url": "u",
          "category": "Terrenos, sítios e fazendas"}
    assert olx.converter(ad).tipo == "terreno"


def test_olx_formato_rsc():
    (apto,) = olx.extrair(ler("olx_rsc.html"))
    assert apto.id == "7002" and apto.quartos == 2


def test_olx_pagina_sem_dados_gera_erro_claro():
    with pytest.raises(olx.PaginaInesperada):
        olx.extrair("<html>captcha</html>")


def test_olx_url_pagina_substitui_parametro_o():
    base = "https://www.olx.com.br/imoveis/venda/7-lagoas?pe=500000&o=3"
    assert olx.url_pagina(base, 1) == "https://www.olx.com.br/imoveis/venda/7-lagoas?pe=500000"
    assert olx.url_pagina(base, 2).endswith("pe=500000&o=2")


def test_olx_coletar_para_em_pagina_repetida_e_grava_debug():
    cliente, salvos = ClienteFalso([ler("olx.html"), ler("olx.html")]), {}
    imoveis = olx.coletar(cliente, {"urls": ["https://olx/busca"], "paginas": 5}, salvos.__setitem__)
    assert len(imoveis) == 3 and len(cliente.urls) == 2
    assert "olx-u1-p1.html" in salvos


def test_olx_mantem_o_que_ja_veio_quando_pagina_falha():
    cliente = ClienteFalso([ler("olx.html"), ErroHttp("HTTP 403")])
    imoveis = olx.coletar(cliente, {"urls": [{"url": "https://olx/b", "paginas": 3}]}, _nada)
    assert len(imoveis) == 3


def test_olx_erro_sem_nenhum_anuncio_sobe():
    with pytest.raises(ErroHttp):
        olx.coletar(ClienteFalso([ErroHttp("HTTP 403")]), {"urls": ["https://olx/b"]}, _nada)


# ---------- ZAP / Viva Real ----------

def test_zap_extrai_listagens_validas():
    (casa, lote), total = grupozap.extrair(ler("zap.json"), "zap")
    assert total == 2
    assert casa.fonte == "zap" and casa.id == "2612345678" and casa.preco == 450000
    assert casa.url == ("https://www.zapimoveis.com.br/imovel/"
                        "venda-casa-3-quartos-jardim-cambui-sete-lagoas-mg-150m2-id-2612345678/")
    assert (casa.tipo, casa.area, casa.quartos, casa.banheiros, casa.vagas) == ("casa", 150, 3, 2, 2)
    assert (casa.cidade, casa.estado, casa.bairro) == ("Sete Lagoas", "MG", "Jardim Cambuí")
    assert casa.iptu == 900 and casa.vendedor == "Imobiliária Lagoa" and casa.tipo_vendedor == "imobiliaria"
    assert casa.foto == "https://resizedimgs.zapimoveis.com.br/fit-in/800x600/named.images.sp/abc/foto.jpg"
    assert lote.tipo == "terreno" and lote.area == 360 and lote.tipo_vendedor == ""


def test_vivareal_usa_dominio_proprio():
    (casa, _), _ = grupozap.extrair(ler("zap.json"), "vivareal")
    assert casa.fonte == "vivareal" and casa.url.startswith("https://www.vivareal.com.br/imovel/")
    assert grupozap.cabecalhos("vivareal")["x-domain"] == ".vivareal.com.br"


def test_zap_url_api_monta_filtros_e_paginacao():
    url = grupozap.url_api("zap", {"cidade": "Sete Lagoas"}, 3, {"preco_max": 500000, "preco_min": 50000})
    assert url.startswith("https://glue-api.zapimoveis.com.br/v2/listings?")
    assert "addressCity=Sete+Lagoas" in url and "addressState=Minas+Gerais" in url
    assert "addressLocationId=BR%3EMinas+Gerais%3ENULL%3ESete+Lagoas" in url
    assert "business=SALE" in url and "priceMax=500000" in url and "priceMin=50000" in url
    assert f"from={2 * grupozap.POR_PAGINA}" in url


@pytest.mark.parametrize("texto", ["<html>bloqueado</html>", '{"erro": 1}', "[]"])
def test_zap_resposta_estranha_gera_erro_claro(texto):
    with pytest.raises(grupozap.RespostaInesperada):
        grupozap.extrair(texto, "zap")


def test_zap_coletar_para_ao_atingir_total_e_manda_cabecalhos():
    cliente, salvos = ClienteFalso([ler("zap.json")]), {}
    imoveis = grupozap.coletar("zap", cliente, {"buscas": ["Sete Lagoas"], "paginas": 5}, salvos.__setitem__)
    assert len(imoveis) == 2 and len(cliente.urls) == 1
    assert cliente.cabecalhos[0]["x-domain"] == ".zapimoveis.com.br"
    assert "zap-b1-p1.json" in salvos


def test_zap_cidade_com_falha_nao_derruba_as_outras():
    cliente = ClienteFalso([ErroHttp("HTTP 403"), ler("zap.json")])
    imoveis = grupozap.coletar("zap", cliente, {"buscas": ["A", {"cidade": "B"}]}, _nada)
    assert len(imoveis) == 2


def test_zap_todas_as_buscas_falhando_sobe_erro():
    with pytest.raises(ErroHttp):
        grupozap.coletar("zap", ClienteFalso([ErroHttp("HTTP 403")]), {"buscas": ["A"]}, _nada)


# ---------- Imobiliárias (JSON-LD) ----------

def test_imobiliaria_le_real_estate_listing_com_main_entity():
    (apto,) = imobiliarias.extrair(ler("imobiliaria.html"), "https://www.imob.example/venda")
    assert apto.titulo == "Apartamento 3 quartos no Boa Vista" and apto.preco == 380000
    assert apto.url == "https://www.imob.example/imovel/apto-boa-vista"
    assert (apto.tipo, apto.area, apto.quartos, apto.banheiros) == ("apartamento", 92, 3, 2)
    assert (apto.cidade, apto.estado, apto.bairro) == ("Sete Lagoas", "MG", "Boa Vista")
    assert apto.vendedor == "imob.example" and apto.tipo_vendedor == "imobiliaria"
    assert apto.foto == "https://imob.example/a1.jpg"


def test_imobiliaria_offer_direto_usa_cidade_padrao_e_tipo_pelo_nome():
    html = ('<script type="application/ld+json">{"@type": "Offer", "price": 150000, '
            '"itemOffered": {"@type": "Product", "name": "Lote no Eldorado"}}</script>'
            '<script type="application/ld+json">{quebrado</script>')
    (lote,) = imobiliarias.extrair(html, "https://x.example/", "Paraopeba", "Imob X")
    assert lote.tipo == "terreno" and lote.cidade == "Paraopeba" and lote.vendedor == "Imob X"


def test_imobiliarias_coletar_isola_site_fora_do_ar():
    cliente = ClienteFalso([ErroHttp("HTTP 500"), ler("imobiliaria.html")])
    urls = ["https://a.example/", {"url": "https://b.example/", "cidade": "Matozinhos"}]
    (apto,) = imobiliarias.coletar(cliente, {"urls": urls}, _nada)
    assert apto.cidade == "Sete Lagoas"  # o site informa a cidade; o padrão só vale sem ela


def test_imobiliarias_todos_fora_do_ar_sobe_erro():
    with pytest.raises(RuntimeError, match="nenhum site"):
        imobiliarias.coletar(ClienteFalso([ErroHttp("x")]), {"urls": ["https://a.example/"]}, _nada)


def test_registro_tem_todas_as_fontes():
    assert set(FONTES) == {"olx", "zap", "vivareal", "chavesnamao", "imobiliarias"}


def test_zap_sem_titulo_ganha_titulo_montado_dos_dados():
    item = {"listing": {"id": "5", "title": "", "unitTypes": ["HOME"], "usableAreas": ["110"], "bedrooms": [1],
                        "pricingInfos": [{"price": "200000"}], "address": {"neighborhood": "Cidade de Deus"}},
            "link": {"href": "/imovel/5/"}}
    assert grupozap.converter(item, "zap").titulo == "Casa 1 quarto, 110 m² - Cidade de Deus"
    item["listing"].update(unitTypes=["ALLOTMENT_LAND"], bedrooms=[0], address={})
    assert grupozap.converter(item, "zap").titulo == "Lote 110 m²"


def test_zap_foto_no_formato_novo_troca_todos_os_marcadores():
    item = {"listing": {"id": "7", "title": "Casa com 3 Quartos à venda",
                        "pricingInfos": [{"price": "300000"}]},
            "link": {"href": "/imovel/7/"},
            "medias": [{"type": "IMAGE", "url": "https://resizedimgs.zapimoveis.com.br/img/vr-listing/abc/"
                        "{description}.jpg?action={action}&dimension={width}x{height}"}]}
    foto = grupozap.converter(item, "zap").foto
    assert foto == ("https://resizedimgs.zapimoveis.com.br/img/vr-listing/abc/"
                    "casa-com-3-quartos-a-venda.jpg?action=fit-in&dimension=800x600")
    assert "{" not in foto and "}" not in foto


def test_zap_marcador_desconhecido_nao_fica_na_url():
    item = {"listing": {"id": "8", "title": "", "pricingInfos": [{"price": "300000"}]}, "link": {"href": "/x/"},
            "medias": [{"url": "https://img.example/{description}/{novo}.jpg?a={action}"}]}
    assert grupozap.converter(item, "zap").foto == "https://img.example/imovel/foto.jpg?a=fit-in"


def test_imobiliarias_le_sites_diferentes_ao_mesmo_tempo_e_o_mesmo_site_em_fila():
    import threading

    juntos, ordem = threading.Barrier(2, timeout=5), []

    class Cliente:
        def get(self, url, **_):
            ordem.append(url)
            if url.endswith("/1"):  # só passa se a.example e b.example forem lidos ao mesmo tempo
                juntos.wait()
            return ler("imobiliaria.html")

    urls = ["https://a.example/1", "https://a.example/2", "https://b.example/1"]
    achados = imobiliarias.coletar(Cliente(), {"urls": urls}, _nada)
    assert [a.vendedor for a in achados] == ["a.example", "a.example", "b.example"]  # mantém a ordem do config
    assert ordem.index("https://a.example/1") < ordem.index("https://a.example/2")
