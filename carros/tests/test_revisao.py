"""Regressões apontadas na revisão de código."""
import json

import pytest
import requests

from buscador import historico
from buscador.config import ConfigInvalida, de_dict
from buscador.fontes import instagram
from buscador.modelos import Anuncio
from buscador.texto import ano_de
from buscador import filtros


class Resp:
    def __init__(self, status, corpo=None):
        self.status_code, self._corpo = status, corpo

    def json(self):
        return self._corpo


def test_historico_404_e_primeira_execucao(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(404))
    assert historico.carregar_anterior("https://x/anuncios.json") == {}


def test_historico_fora_do_ar_aborta_em_vez_de_apagar(monkeypatch):
    chamadas = []

    def get(*a, **k):
        chamadas.append(1)
        raise requests.ConnectionError("caiu")

    monkeypatch.setattr(historico.requests, "get", get)
    monkeypatch.setattr(historico, "PAUSA_S", 0)
    with pytest.raises(historico.HistoricoIndisponivel):
        historico.carregar_anterior("https://x/anuncios.json")
    assert len(chamadas) == historico.TENTATIVAS


def test_historico_503_aborta(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(503))
    monkeypatch.setattr(historico, "PAUSA_S", 0)
    with pytest.raises(historico.HistoricoIndisponivel):
        historico.carregar_anterior("https://x/anuncios.json")


def test_historico_que_nao_e_dict_vira_vazio(monkeypatch):
    monkeypatch.setattr(historico.requests, "get", lambda *a, **k: Resp(200, [1, 2]))
    assert historico.carregar_anterior("https://x/anuncios.json") == {}


def _a(**k):
    base = dict(fonte="olx", id="1", titulo="Gol 2012", preco=30000, url="https://u")
    return Anuncio(**{**base, **k})


def test_recentes_ignora_item_quebrado_e_os_vistos_agora_fora_do_filtro():
    anterior = {"anuncios": [
        {"chave": "olx:9", "fonte": "olx", "id": "9"},  # incompleto
        {**_a(id="2").para_dict(), "ultimo_visto": "2026-12-14"},  # visto agora, mas filtrado
        {**_a(id="3").para_dict(), "ultimo_visto": "2026-12-14"},  # sumiu: mantém
        "lixo",
    ]}
    mantidos = historico.recentes_nao_vistos([], anterior, "2026-12-15", vistos_agora={"olx:2"})
    assert [a.id for a in mantidos] == ["3"]


@pytest.mark.parametrize("legenda, preco", [
    ("Onix 2016 R$ 45.900, entrada R$ 15.000", 45900),
    ("HB20 2017\nEntrada de R$ 10.000 + 48x de R$ 1.200\nValor: R$ 52.000", 52000),
    ("Gol 2012 por 28 mil, entrada 8 mil", 28000),
])
def test_preco_ignora_entrada_e_parcela(legenda, preco):
    assert instagram.preco_da_legenda(legenda) == preco


@pytest.mark.parametrize("legenda", ["VENDIDO! Civic 2014 R$ 55.000", "Onix 2018 R$ 50.000 - reservado", "Fusion 2013 vendida"])
def test_post_vendido_nao_vira_anuncio(legenda):
    post = {"id": "1", "caption": legenda, "permalink": "https://ig/p/1", "media_type": "IMAGE", "media_url": "x"}
    assert instagram.converter(post, "L") is None


def test_post_antigo_nao_vira_anuncio():
    post = {"id": "1", "caption": "Civic 2014 R$ 55.000", "permalink": "https://ig/p/1", "media_type": "IMAGE",
            "media_url": "x", "timestamp": "2020-01-01T10:00:00+0000"}
    assert instagram.converter(post, "L") is None


def test_ano_prefere_ano_modelo_e_ignora_ipva():
    assert ano_de("Onix 2015/2016 IPVA 2026 pago") == 2016
    assert ano_de("Gol 2012 IPVA 2026 pago") == 2012
    assert ano_de("2019/2020") == 2020


def test_favorito_do_instagram_nao_usa_a_legenda_inteira():
    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}, "favoritos": [{"nome": "Gol"}], "financiamento": {}})
    a = _a(fonte="instagram", titulo="Corolla 2015 impecável", versao="Aceitamos troca: Gol, Onix")
    assert filtros.favorito_de(a, cfg.favoritos) == ""


def test_termos_como_texto_vira_lista():
    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}, "favoritos": [{"nome": "Gol", "termos": "gol"}], "financiamento": {}})
    assert cfg.favoritos[0].termos == ("gol",)


def test_termos_invalidos_dao_erro_claro():
    with pytest.raises(ConfigInvalida):
        de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}, "favoritos": [{"nome": "Gol", "termos": 5}], "financiamento": {}})


def _cliente_que_falha(mensagem):
    class C:
        def get(self, url, **_):
            raise RuntimeError(mensagem)
    return C()


def test_instagram_token_vencido_aparece_como_falha(monkeypatch):
    monkeypatch.setenv("IG_TOKEN", "T")
    monkeypatch.setenv("IG_USER_ID", "1")
    erro = 'HTTP 400 {"error":{"message":"Session has expired","code":190}}'
    with pytest.raises(RuntimeError, match="vencido"):
        instagram.coletar(_cliente_que_falha(erro), {"contas": [{"nome": "a", "instagram": "a"}]}, None)


def test_instagram_todas_as_contas_falhando_aparece_como_falha(monkeypatch):
    monkeypatch.setenv("IG_TOKEN", "T")
    monkeypatch.setenv("IG_USER_ID", "1")
    contas = [{"nome": "a", "instagram": "a"}, {"nome": "b", "instagram": "b"}]
    with pytest.raises(RuntimeError, match="nenhuma conta"):
        instagram.coletar(_cliente_que_falha("HTTP 400 conta pessoal"), {"contas": contas}, None)


def test_olx_mantem_paginas_lidas_quando_a_seguinte_vira_captcha():
    from buscador.fontes import olx
    from conftest import ler

    class C:
        n = 0

        def get(self, url, **_):
            C.n += 1
            return ler("olx_rsc.html") if C.n == 1 else "<html>captcha</html>"

    anuncios = olx.coletar(C(), {"urls": ["https://www.olx.com.br/x"], "paginas": 3}, lambda *_: None)
    assert anuncios


def test_mesmo_carro_em_duas_fontes_aparece_uma_vez():
    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}, "favoritos": [], "financiamento": {}})
    do_site = _a(fonte="lojas", id="autocerto-1", titulo="Fiat Mobi Like 2023", preco=49900, ano=2023,
                 vendedor="LM Veículos", tipo_vendedor="loja", foto="", km=None)
    do_mobiauto = _a(fonte="mobiauto", id="mobiauto-9", titulo="Fiat Mobi Like 2023", preco=49900, ano=2023,
                     vendedor="Lm Veiculos", tipo_vendedor="loja", foto="https://f", km=30000)
    outro = _a(fonte="olx", id="5", titulo="Fiat Mobi 2023", preco=49900, ano=2023, vendedor="Outra loja")
    resultado = filtros.aplicar([do_mobiauto, do_site, outro], cfg)
    assert sorted(a.fonte for a in resultado) == ["lojas", "olx"]
    unico = next(a for a in resultado if a.fonte == "lojas")
    assert unico.foto == "https://f" and unico.km == 30000  # completa com o que faltava


def test_particular_sem_nome_nao_e_juntado():
    cfg = de_dict({"busca": {"preco_max": 60000, "cidades": ["*"]}, "favoritos": [], "financiamento": {}})
    a, b = _a(id="1", vendedor="", ano=2012), _a(id="2", vendedor="", ano=2012)
    assert len(filtros.aplicar([a, b], cfg)) == 2


def test_autocerto_descarta_motos_de_marcas_e_modelos_conhecidos():
    from buscador.fontes.autocerto import _e_moto

    for marca, modelo in [("Honda", "CB TWISTER"), ("Honda", "ADV 160"), ("Shineray", "SBM 400 S"), ("BMW", "G 310 GS")]:
        assert _e_moto(marca, modelo), modelo
    for marca, modelo in [("Honda", "CIVIC"), ("BMW", "320i"), ("Chevrolet", "S10"), ("Peugeot", "2008"), ("Fiat", "FIORINO")]:
        assert not _e_moto(marca, modelo), modelo


def test_autocerto_le_link_com_pasta_da_unidade():
    from pathlib import Path
    from buscador.fontes import autocerto

    html = Path(__file__).parent.joinpath("fixtures", "autocerto.html").read_text(encoding="utf-8")
    com_pasta = html.replace('href="/Veiculo/', 'href="/setelagoas/Veiculo/')
    anuncios = autocerto.extrair(com_pasta, "https://carmoseminovos.com.br/setelagoas/Veiculos", "Carmo")
    assert anuncios and len(anuncios) == len(autocerto.extrair(html, "https://x.com.br/Veiculos", "X"))
    assert anuncios[0].url.startswith("https://carmoseminovos.com.br/setelagoas/Veiculo/")


def test_olx_bloqueada_numa_cidade_nao_tenta_as_outras():
    from buscador.fontes import olx
    from buscador.http import ErroHttp

    urls = []

    class Barrado:
        def get(self, url, **_):
            urls.append(url)
            raise ErroHttp(f"{url}: HTTP 403 bloqueado")

    with pytest.raises(ErroHttp):
        olx.coletar(Barrado(), {"urls": ["https://olx/a", "https://olx/b"]}, lambda *_: None)
    assert len(urls) == 1


def test_junta_carro_da_loja_repetido_na_olx_sem_nome_da_loja():
    from buscador.filtros import juntar_repetidos
    from buscador.modelos import Anuncio

    webmotors = Anuncio(fonte="webmotors", id="w1", titulo="RENAULT SANDERO 1.0", preco=59900, url="w",
                        marca="RENAULT", modelo="SANDERO", ano=2022, km=85000, vendedor="Point Car")
    olx = Anuncio(fonte="olx", id="o1", titulo="Renault Sandero GT Line", preco=59900, url="o",
                  marca="Renault", modelo="Sandero GT Line Flex", ano=2022, km=85000, foto="f.jpg")
    outro_km = olx.com(id="o2", km=40000)
    unicos = juntar_repetidos([olx, webmotors, outro_km])
    assert sorted(a.id for a in unicos) == ["o2", "w1"]
    escolhido = next(a for a in unicos if a.id == "w1")
    assert escolhido.vendedor == "Point Car" and escolhido.foto == "f.jpg"


def test_sem_km_nao_junta_pela_ficha():
    from buscador.filtros import juntar_repetidos
    from buscador.modelos import Anuncio

    a = Anuncio(fonte="olx", id="1", titulo="Gol", preco=30000, url="u", marca="VW", modelo="Gol", ano=2012)
    assert len(juntar_repetidos([a, a.com(id="2")])) == 2


@pytest.mark.parametrize("codigo, aviso", [(10, "sem permissão"), (200, "bloqueado pela Meta"), (190, "vencido"), (4, "limite")])
def test_instagram_para_no_primeiro_erro_que_vale_para_todas_as_contas(monkeypatch, codigo, aviso):
    monkeypatch.setenv("IG_TOKEN", "t")
    monkeypatch.setenv("IG_USER_ID", "1")
    pedidos = []

    class Recusado:
        def get(self, url, **_):
            pedidos.append(url)
            raise RuntimeError(f'HTTP 400 {{"error":{{"message":"x","code":{codigo}}}}}')

    contas = [{"nome": n, "instagram": n} for n in "abc"]
    with pytest.raises(RuntimeError, match=aviso):
        instagram.coletar_com_perfis(Recusado(), {"contas": contas}, lambda *_: None)
    assert len(pedidos) == 1
