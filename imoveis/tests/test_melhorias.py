import pytest

from buscador import avisos, filtros, referencia
from buscador.fontes import olx
from buscador.modelos import Imovel
from conftest import ClienteFalso, config_base, ler


def _im(id="1", titulo="Casa 3 quartos", preco=300000, area=100, bairro="Centro", fonte="olx", **extra):
    return Imovel(fonte=fonte, id=id, titulo=titulo, preco=preco, url="u", tipo="casa",
                  cidade="Sete Lagoas", bairro=bairro, area=area, quartos=3, **extra)


# ---------- avisos de ágio/repasse ----------

@pytest.mark.parametrize("titulo", [
    "Passo financiamento de apartamento", "Vendo ágio de casa no Canaã", "Repasse apartamento 2 quartos",
    "Apartamento financiado pelo minha casa minha vida", "Transfiro financiamento Caixa",
    "Cessão de direitos de casa", "Assumir parcelas de R$ 900",
])
def test_aviso_de_repasse(titulo):
    assert avisos.aviso_de(_im(titulo=titulo)) == avisos.REPASSE


@pytest.mark.parametrize("titulo", [
    "Casa 3 quartos aceita financiamento", "Apartamento novo, financiamento facilitado", "Casa no Passos",
    "VENDO CASA EM PRUDENTE DE MORAIS - COM HABITE-SE - PODE SER FINANCIADA!",
])
def test_anuncio_comum_nao_ganha_aviso(titulo):
    assert avisos.aviso_de(_im(titulo=titulo)) == ""


def test_aplicar_marca_aviso(cfg):
    (im,) = filtros.aplicar([_im(titulo="Passo financiamento de casa")], cfg)
    assert im.aviso == avisos.REPASSE


def test_repasse_fica_fora_da_media_e_sem_selo_de_barato():
    lista = [_im(id=str(n)) for n in range(4)] + [_im(id="r", preco=50000, aviso=avisos.REPASSE)]
    dados = {d["id"]: d for d in referencia.anotar(lista)}
    assert dados["r"]["abaixo_pct"] is None and dados["r"]["m2_referencia"] is None
    assert dados["0"]["m2_referencia"] == 3000  # a mediana não foi puxada pelo repasse


# ---------- anúncio publicado de novo ----------

def test_mesmo_anuncio_publicado_duas_vezes_na_mesma_fonte_vira_um():
    a = _im(id="1", titulo="Imóvel em ótima região  Apartamento", bairro="", preco=87819, area=45)
    b = a.com(id="2", titulo="imóvel em ótima região apartamento")
    c = a.com(id="3", fonte="zap")  # outra fonte sem bairro: não dá para ter certeza
    assert {i.id for i in filtros.juntar_repetidos([a, b, c])} == {"1", "3"}


def test_titulo_igual_com_preco_ou_area_diferente_nao_junta():
    a = _im(id="1", bairro="")
    assert len(filtros.juntar_repetidos([a, a.com(id="2", preco=1), a.com(id="3", area=99)])) == 3


# ---------- OLX com faixa de preço na URL ----------

def test_olx_poe_faixa_de_preco_na_url():
    url = olx.com_faixa_de_preco("https://www.olx.com.br/imoveis/venda/7-lagoas", 50000, 500000)
    assert url == "https://www.olx.com.br/imoveis/venda/7-lagoas?ps=50000&pe=500000"


def test_olx_respeita_faixa_que_ja_esta_na_url():
    url = olx.com_faixa_de_preco("https://www.olx.com.br/x?pe=300000", 50000, 500000)
    assert url == "https://www.olx.com.br/x?pe=300000&ps=50000"
    assert olx.com_faixa_de_preco("https://www.olx.com.br/x", 0, None) == "https://www.olx.com.br/x"


def test_olx_coletar_pede_com_faixa_de_preco():
    cliente = ClienteFalso([ler("olx.html"), ler("olx.html")])
    olx.coletar(cliente, {"urls": ["https://olx/b"], "paginas": 2, "preco_min": 50000, "preco_max": 500000},
                lambda *_: None)
    assert cliente.urls == ["https://olx/b?ps=50000&pe=500000", "https://olx/b?ps=50000&pe=500000&o=2"]


def test_anuncio_guardado_do_historico_nao_duplica_o_republicado():
    novo = _im(id="novo", fonte="zap")
    antigo = _im(id="antigo", fonte="zap")
    outro = _im(id="outro", fonte="zap", preco=1)
    assert filtros.sem_os_ja_presentes([antigo, outro], [novo]) == [outro]


@pytest.mark.parametrize("titulo", [
    "Não dá financiamento pois a documentação não está pronta", "Casa sem escritura no Iraque",
    "Lote de posse, só contrato", "Casa contrato de gaveta", "Não aceita financiamento", "Imóvel em usucapião",
])
def test_aviso_de_documentacao(titulo):
    assert avisos.aviso_de(_im(titulo=titulo)) == avisos.DOCUMENTACAO


def test_casa_com_escritura_nao_ganha_aviso():
    assert avisos.aviso_de(_im(titulo="Casa com escritura e habite-se, aceita financiamento")) == ""


@pytest.mark.parametrize("campos, esperado", [
    ({"condominio": 380000}, {"condominio": None}),  # o preço digitado no campo do condomínio
    ({"condominio": 450, "iptu": 1200}, {"condominio": 450, "iptu": 1200}),
    ({"iptu": 300000}, {"iptu": None}),
    ({"condominio": 9000}, {"condominio": None}),  # mais de 2% do preço (R$ 300 mil)
])
def test_custos_impossiveis_sao_descartados(cfg, campos, esperado):
    (im,) = filtros.aplicar([_im(**campos)], cfg)
    assert {k: getattr(im, k) for k in esperado} == esperado
