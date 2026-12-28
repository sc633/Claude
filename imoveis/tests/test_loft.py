"""Leitor dos sites da Loft/Vista (Ramon Garcias), com o texto das páginas reais de 27/12/2026."""
from buscador.fontes import imobiliarias
from buscador.fontes.plataformas import loft
from buscador.http import Cliente
from conftest import ClienteFalso

BASE = "https://ramongarciasimoveis.com.br/"
MAPA = f"<sitemapindex><loc>{BASE}sitemaps/general.xml</loc><loc>{BASE}sitemaps/imoveis-1.xml</loc></sitemapindex>"


def _pagina(categoria="Casa", status="Venda", codigo="826", titulo="Casa à venda | Interlagos", local="Interlagos, Sete Lagoas - MG",
            valores="<b>Valor venda</b><b>R$ 285.000,00</b>", caracteristicas=("2 Dormitórios", "2 Banheiros", "2 Vagas")):
    itens = "".join(f"<li><svg><path d='M1'/></svg><span>{c}</span></li>" for c in caracteristicas)
    return (f'<head><meta property="og:image" content="https://cdn/f.jpg?a=1&amp;b=2"/></head><body><h1>{titulo}</h1>'
            f"<span>{categoria}</span><span>{status}</span><span>Cód: <!-- -->{codigo}</span><h1>{titulo}</h1><p>{local}</p>"
            f"<p>R$ 1,00</p>{valores}<h4>Características</h4><ul>{itens}</ul><h4>Descrição</h4><p>9 Vagas</p><script>x</script></body>")


def _ler(**campos):
    return loft.converter(_pagina(**campos), f"{BASE}imovel/x-826", "Ramon Garcias Imóveis")


def test_le_a_casa_e_ignora_a_descricao():
    casa = _ler()
    assert casa.id == "ramongarciasimoveis-826" and casa.preco == 285000 and casa.tipo == "casa"
    assert (casa.bairro, casa.cidade, casa.estado) == ("Interlagos", "Sete Lagoas", "MG")
    assert (casa.quartos, casa.banheiros, casa.vagas, casa.condominio) == (2, 2, 2, None)
    assert casa.titulo == "Casa à venda | Interlagos" and casa.foto == "https://cdn/f.jpg?a=1&b=2"
    assert casa.vendedor == "Ramon Garcias Imóveis" and casa.tipo_vendedor == "imobiliaria"


def test_area_de_casa_so_vale_a_privativa_e_de_lote_a_total():
    total, privativa = ("Área Total", "360m²"), ("Área Privativa", "119.51m²")
    assert _ler(caracteristicas=total).area is None  # é o tamanho do lote
    assert _ler(caracteristicas=total + privativa).area == 119
    lote = _ler(categoria="Lote em Condominio Fechado", caracteristicas=total,
                valores="<b>Valor venda</b><b>R$ 365.000,00</b><b>Condomínio</b><b>R$ 535,00</b>")
    assert (lote.tipo, lote.area, lote.condominio, lote.quartos) == ("terreno", 360, 535, None)
    assert _ler(categoria="Apartamento", caracteristicas=total).area == 360


def test_quartos_usa_o_maior_numero_informado():
    assert _ler(titulo="Casa de 3 Quartos", caracteristicas=("2 Dormitórios", "1 Suíte")).quartos == 3
    assert _ler(caracteristicas=("1 Suíte",)).quartos == 1
    assert _ler(caracteristicas=()).quartos is None


def test_aluguel_sem_preco_ou_pagina_estranha_ficam_de_fora():
    assert _ler(status="Aluguel") is None
    assert _ler(valores="<b>Consulte</b>") is None
    assert loft.converter("<html></html>", BASE, "x") is None


def test_segue_o_mapa_do_site_so_na_cidade_e_no_proprio_site():
    links = [f"{BASE}imovel/casa-sete-lagoas-mg-1", f"{BASE}imovel/casa-inhauma-mg-2", "https://outro.com/imovel/casa-sete-lagoas-mg-3",
             f"{BASE}imovel/casa-sete-lagoas-mg-4", f"{BASE}imovel/casa-sete-lagoas-mg-1"]
    imoveis = "".join(f"<loc>{link}</loc>" for link in links)
    cliente = ClienteFalso([MAPA, imoveis, RuntimeError("HTTP 500"), _pagina(codigo="4")])
    entrada = {"url": BASE, "plataforma": "loft", "vendedor": "Ramon"}
    achados = imobiliarias.coletar(cliente, {"urls": [entrada]}, lambda *_: None)
    assert [i.id for i in achados] == ["ramongarciasimoveis-4"]
    assert cliente.urls == [f"{BASE}sitemap.xml", f"{BASE}sitemaps/imoveis-1.xml", links[0], links[3]]


def test_para_depois_de_falhas_seguidas():
    imoveis = "".join(f"<loc>{BASE}imovel/casa-sete-lagoas-mg-{n}</loc>" for n in range(20))
    cliente = ClienteFalso([MAPA, imoveis, *[RuntimeError("HTTP 403")] * 20])
    assert loft.coletar(cliente, {"url": BASE}, lambda *_: None) == []
    assert len(cliente.urls) == 2 + loft.FALHAS_SEGUIDAS_MAX


def test_pausa_menor_so_para_a_pagina_que_pede(monkeypatch):
    esperas = []
    monkeypatch.setattr("buscador.http.time.sleep", esperas.append)
    sessao = type("S", (), {"get": lambda *_, **k: type("R", (), {"status_code": 200, "text": "ok"})()})()
    cliente = Cliente(sessao, pausa_s=5)
    cliente.get("https://x/", pausa_s=1.0)
    cliente.get("https://x/")
    assert 1 <= esperas[0] <= 2 and 5 <= esperas[1] <= 6
