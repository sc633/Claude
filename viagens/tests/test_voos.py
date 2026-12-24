import copy
from datetime import date

import pytest

from buscador import voos
from buscador.config import ErroConfig, validar
from buscador.http import ErroHttp
from test_viagens import com_opcao

HOJE = date(2026, 12, 23)
KAYAK = """<p>Ida e volta mais barata</p><b>R$&nbsp;783</b> Preços típicos: R$ 848-R$ 1.489 GOL
Voo só de ida mais barato <b>R$ 408</b> Preços típicos: R$ 463-R$ 923"""
MOMONDO = """Voos baratos para Porto Seguro a partir de R$ 420 <i>Este é o preço do voo só de ida mais barato</i>
Os preços típicos costumam variar de R$ 1.058 a R$ 1.804. O preço mais baixo encontrado recentemente
para esta rota foi R$ 777."""
MUNDI = """Ida e volta a partir de <b>R$ 783</b> Só ida a partir de <b>R$ 408</b>
geralmente custam entre R$ 1.058 e R$ 1.804 em março"""
FONTES = {"kayak": "https://www.kayak.com.br/voos/x", "momondo": "https://www.momondo.com.br/passagem/x",
          "mundi": "https://www.mundi.com.br/voos/x"}
PAGINAS = {FONTES["kayak"]: KAYAK, FONTES["momondo"]: MOMONDO, FONTES["mundi"]: MUNDI}
OPCAO = {"categoria": "aviao", "preco": 300, "link": FONTES["kayak"], "fontes_voo": FONTES,
         "fonte": "x", "visto_em": "2026-01-01", "confirmado": False}
DADOS = {"rotas": [{"id": "porto-seguro", "opcoes": [OPCAO, {"categoria": "onibus", "preco": 10}]}]}


class ClienteFalso:
    def __init__(self, paginas):
        self.paginas = paginas

    def get(self, url, parar_em=frozenset()):
        if url not in self.paginas:
            raise ErroHttp("HTTP 403")
        return self.paginas[url]


@pytest.mark.parametrize("site, pagina, ida, volta, faixa", [
    ("kayak", KAYAK, 408, 783, (848, 1489)),
    ("momondo", MOMONDO, 420, 777, (1058, 1804)),
    ("mundi", MUNDI, 408, 783, (1058, 1804)),
])
def test_le_precos_de_cada_site(site, pagina, ida, volta, faixa):
    lido = voos.ler(site, pagina)
    assert (lido["ida"], lido["ida_volta"]) == (ida, volta)
    assert (lido["normal_de"], lido["normal_ate"]) == faixa


def test_pagina_sem_os_precos_nao_e_lida():
    assert voos.ler("kayak", "<html>Challenge Validation</html>") is None


def test_media_das_tres_fontes_sem_alterar_a_entrada():
    original = copy.deepcopy(DADOS)
    novo = voos.atualizar(DADOS, ClienteFalso(PAGINAS), HOJE)["rotas"][0]["opcoes"]
    assert novo[0]["preco"] == 412
    assert novo[0]["ida_volta"] == {"menor": 781, "normal_de": 988, "normal_ate": 1699}
    assert [f["nome"] for f in novo[0]["comparacao"]] == ["Kayak", "Momondo", "Mundi"]
    assert novo[0]["fonte"] == "média de Kayak, Momondo e Mundi"
    assert (novo[0]["confirmado"], novo[0]["visto_em"]) == (False, "2026-12-23")
    assert novo[1] == DADOS["rotas"][0]["opcoes"][1]
    assert DADOS == original


def test_com_menos_de_tres_fontes_nao_faz_media():
    paginas = {u: p for u, p in PAGINAS.items() if "mundi" not in u}
    assert voos.atualizar(DADOS, ClienteFalso(paginas), HOJE) == DADOS


@pytest.mark.parametrize("fontes", [{"outro": "https://outro.com/"}, {"kayak": "https://www.mundi.com.br/"}, ["kayak"]])
def test_config_recusa_fonte_de_voo_invalida(fontes):
    with pytest.raises(ErroConfig, match="fontes_voo"):
        validar(com_opcao(fontes_voo=fontes))


SITE = {"nome": "Kayak", "ida": 1, "ida_volta": 2, "link": "https://exemplo.com"}
FAIXA = {"menor": 1, "normal_de": 2, "normal_ate": 3}


@pytest.mark.parametrize("extra", [
    {"comparacao": [SITE]}, {"ida_volta": FAIXA}, {"comparacao": [SITE], "ida_volta": None},
    {"comparacao": [], "ida_volta": FAIXA}, {"comparacao": [{**SITE, "ida": None}], "ida_volta": FAIXA},
])
def test_config_recusa_comparacao_incompleta(extra):
    with pytest.raises(ErroConfig, match="ida_volta"):
        validar(com_opcao(**extra))


def test_config_aceita_comparacao_completa():
    assert validar(com_opcao(comparacao=[SITE], ida_volta=FAIXA))
