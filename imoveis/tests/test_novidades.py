"""Abas Leilão, Loteamentos e Na planta: leitura do PNCP, lista mantida à mão e regras da tela."""
import json
import shutil
import subprocess
from datetime import datetime
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import pytest

from buscador import empreendimentos, leiloes
from buscador.http import Cliente
from conftest import RAIZ

AGORA = datetime(2026, 6, 10, 7, 41, tzinfo=ZoneInfo("America/Sao_Paulo"))
REGRAS = RAIZ / "site" / "novidades-regras.js"
precisa_node = pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")


def _compra(**campos):  # formato real da resposta de 27/12/2026
    return {"numeroControlePNCP": "24996969000122-1-000069/2026", "sequencialCompra": 69, "numeroCompra": "2", "anoCompra": 2026,
            "situacaoCompraNome": "Divulgada no PNCP", "orgaoEntidade": {"cnpj": "24996969000122", "razaoSocial": "MUNICIPIO DE SETE LAGOAS"},
            "objetoCompra": "ALIENAÇÃO DAS ÁREAS DE TERRENO PERTENCENTES AO PATRIMÔNIO PÚBLICO", "dataPublicacaoPncp": "2026-06-01T10:00:00",
            "dataEncerramentoProposta": "2026-06-24T08:30:00", "linkSistemaOrigem": "https://app2.licitardigital.com.br/pesquisa/102408", **campos}


class Portal:
    def __init__(self, paginas):
        self.paginas, self.pedidos = paginas, []

    def get(self, url, **_):
        q = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        self.pedidos.append(q)
        if q["codigoModalidadeContratacao"] == "13":
            return ""  # nenhum leilão presencial: o portal responde vazio
        return json.dumps({"data": self.paginas[int(q["pagina"]) - 1], "totalPaginas": len(self.paginas)})


def test_le_so_leilao_de_terreno_ou_imovel_em_todas_as_paginas():
    moveis = _compra(numeroControlePNCP="x", objetoCompra="Venda de bens móveis inservíveis (sucatas)")
    portal = Portal([[moveis, _compra()], [_compra(numeroControlePNCP="y", objetoCompra="Alienação de bens imóveis", linkSistemaOrigem="javascript:x")]])
    r = leiloes.atualizar(portal, None, AGORA)
    assert [x["id"] for x in r["lista"]] == ["24996969000122-1-000069/2026", "y"]
    primeiro = r["lista"][0]
    assert primeiro["numero"] == "2/2026" and primeiro["sessao"] == "2026-06-24T08:30:00"
    assert primeiro["edital"] == "https://pncp.gov.br/app/editais/24996969000122/2026/69"
    assert r["lista"][1]["lances"] == "" and r["conferido_em"].startswith("2026-06-10") and "erro" not in r
    assert portal.pedidos[0]["codigoMunicipioIbge"] == "3167202" and portal.pedidos[0]["dataFinal"] == "20260610"


def test_portal_fora_do_ar_mantem_os_leiloes_que_ja_estavam():
    class Fora:
        def get(self, *_, **__):
            raise RuntimeError("HTTP 500")

    antes = {"lista": [{"id": "a"}], "conferido_em": "2026-06-09T07:00-03:00"}
    r = leiloes.atualizar(Fora(), antes, AGORA)
    assert r["lista"] == [{"id": "a"}] and r["conferido_em"] == antes["conferido_em"] and "500" in r["erro"]
    assert leiloes.atualizar(Fora(), None, AGORA)["lista"] == []


def test_resposta_204_nao_e_erro():
    class Sessao:
        pedidos = 0

        def get(self, *_, **__):
            Sessao.pedidos += 1
            return type("R", (), {"status_code": 204, "text": ""})()

    assert Cliente(Sessao(), pausa_s=0).get("https://pncp.gov.br/x") == "" and Sessao.pedidos == 1


def test_lista_de_empreendimentos_esta_completa_e_com_fonte():
    dados = empreendimentos.carregar()
    datetime.fromisoformat(dados["conferidos_em"])
    comuns = ("nome", "tipo", "empresa", "local", "tamanho", "preco", "pagamento")
    for e, campos in [*((e, (*comuns, "situacao")) for e in dados["loteamentos"]), *((e, (*comuns, "entrega")) for e in dados["na_planta"])]:
        assert all(isinstance(e.get(c), str) and e[c] for c in campos), e["nome"]
        assert e["fontes"] and all(url.startswith("https://") for _, url in e["fontes"]), e["nome"]
        assert all(t == t.lower() and t.isascii() for t in e.get("termos", [])), e["nome"]


def _js(expressao, **valores):
    codigo = f"const N = require({json.dumps(str(REGRAS))}); const v = {json.dumps(valores)}; console.log(JSON.stringify({expressao}))"
    return json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout)


@precisa_node
def test_leilao_fica_marcado_ate_a_hora_da_sessao_em_brasilia():
    lista = [{"id": "jun", "sessao": "2026-06-24T08:30:00", "situacao": "Divulgada no PNCP"},
             {"id": "abr", "sessao": "2026-04-23T08:30:00", "situacao": "Divulgada no PNCP"},
             {"id": "rev", "sessao": "2026-07-01T08:30:00", "situacao": "Revogada"}]
    conta = "(({marcados, passados}) => [marcados.map(x => x.id), passados.map(x => x.id)])(N.separarLeiloes(v.lista, new Date(v.agora)))"
    assert _js(conta, lista=lista, agora="2026-06-24T11:29:00Z") == [["jun"], ["rev", "abr"]]
    assert _js(conta, lista=lista, agora="2026-06-24T11:31:00Z") == [[], ["rev", "jun", "abr"]]
    assert _js("N.separarLeiloes(undefined, new Date())") == {"marcados": [], "passados": []}


@precisa_node
def test_acha_os_anuncios_do_empreendimento_pelo_nome_inteiro():
    anuncios = [{"id": 1, "tipo": "terreno", "titulo": "Condomínio AYA Resort.", "bairro": "Progresso", "preco": 300},
                {"id": 2, "tipo": "terreno", "titulo": "Lote", "bairro": "Vitória da União", "preco": 200},
                {"id": 3, "tipo": "terreno", "titulo": "Lote na rua Himalaya", "bairro": "", "preco": 100},
                {"id": 4, "tipo": "casa", "titulo": "Casa no Aya", "bairro": "", "preco": 100}]
    assert _js("N.anunciosDe({termos: ['aya']}, v.a, ['terreno']).map(x => x.id)", a=anuncios) == [1]
    assert _js("N.anunciosDe({termos: ['vitoria da uniao']}, v.a, ['terreno']).map(x => x.id)", a=anuncios) == [2]
    assert _js("N.anunciosDe({}, v.a, ['terreno'])", a=anuncios) == []


@precisa_node
def test_anuncios_na_planta_so_casas_e_apartamentos():
    t = lambda i, tipo, titulo: {"id": i, "tipo": tipo, "titulo": titulo, "preco": i}
    a = [t(1, "casa", "Casas na planta"), t(2, "terreno", "Lote em lançamento"), t(3, "apartamento", "Apto em CONSTRUÇÃO"),
         t(4, "casa", "Casa com planta aprovada"), t(5, "casa", "Casa em Construção no Iporanga")]
    assert _js("N.anunciosNaPlanta(v.a).map(x => x.id)", a=a) == [1, 3, 5]
