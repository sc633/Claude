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
