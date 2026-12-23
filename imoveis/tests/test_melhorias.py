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


# ---------- favorito por bairro ----------

def _cfg_bairros():
    from buscador.config import de_dict
    return de_dict({"busca": {"preco_max": 500000, "cidades": ["Sete Lagoas"]},
                    "favoritos": [{"nome": "Perto do centro", "bairros": ["Centro", "Nossa Senhora do Carmo", "Canaã"]},
                                  {"nome": "Casa", "tipos": ["casa"]}]})


@pytest.mark.parametrize("bairro, titulo, esperado", [
    ("Centro", "Casa 3 quartos", "Perto do centro"),
    ("CANAA", "Casa", "Perto do centro"),
    ("Nossa Senhora do Carmo II", "Casa", "Perto do centro"),
    ("Progresso", "Casa perto do centro", "Casa"),  # o título não conta quando o bairro veio
    ("Centro Industrial", "Casa", "Casa"),  # outro bairro que só começa igual
    ("", "Vendo casa bairro Canaã", "Perto do centro"),  # sem bairro, procura no título
])
def test_favorito_por_bairro(bairro, titulo, esperado):
    im = _im(bairro=bairro, titulo=titulo)
    assert filtros.favorito_de(im, _cfg_bairros().favoritos) == esperado


def test_config_bairros_normaliza_e_valida():
    from buscador.config import ConfigInvalida, de_dict
    cfg = _cfg_bairros()
    assert cfg.favoritos[0].bairros == ("centro", "nossa senhora do carmo", "canaa")
    with pytest.raises(ConfigInvalida, match="lista de textos"):
        de_dict({"busca": {"preco_max": 1, "cidades": ["x"]}, "favoritos": [{"nome": "A", "bairros": 3}]})


# ---------- terrenos ----------

def _lote(quartos=None, **extra):
    return _im(titulo="Lote", **extra).com(tipo="terreno", quartos=quartos)


def test_mesmo_lote_com_zero_quartos_e_sem_quartos_vira_um():
    cfg = config_base(tipos=["terreno"])
    a, b = _lote(id="1", fonte="zap", quartos=0, area=360), _lote(id="2", fonte="olx", quartos=None, area=360)
    (unico,) = filtros.aplicar([a, b], cfg)
    assert unico.fonte == "zap" and unico.quartos is None


def test_frente_do_terreno_no_lugar_da_area_e_descartada():
    cfg = config_base(tipos=["terreno"])
    frente, certo = filtros.aplicar([_lote(id="1", quartos=0, area=12), _lote(id="2", quartos=0, area=360)], cfg)
    assert frente.area is None and certo.area == 360


def test_config_do_site_busca_terrenos():
    from buscador.config import carregar
    from conftest import RAIZ
    cfg = carregar(RAIZ / "config.yaml")
    assert set(cfg.tipos) == {"casa", "apartamento", "terreno", "rural"}
    lote = _lote(quartos=0, bairro="Boa Vista")
    assert filtros.favorito_de(lote, cfg.favoritos) == "Terreno perto do centro"


def test_area_da_casa_no_sitio_nao_vale_como_area_do_terreno():
    cfg = config_base(tipos=["rural"], preco_max=600000)
    casa, sitio = filtros.aplicar([_im(id="1", area=150).com(tipo="rural"), _im(id="2", area=1440).com(tipo="rural")], cfg)
    assert casa.area is None and sitio.area == 1440
