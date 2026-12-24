import copy
import json

import pytest
import yaml

from buscador.__main__ import main
from buscador.config import ErroConfig, carregar, validar
from conftest import RAIZ

VALIDA = {
    "categorias": ["aviao", "trem"],
    "destaque": "bh-vitoria",
    "rotas": [{
        "id": "bh-vitoria", "origem": "Belo Horizonte", "destino": "Vitória", "uf": "ES", "porque": "Mar",
        "opcoes": [{
            "categoria": "trem", "nome": "Econômica", "saida": "BH", "chegada": "Cariacica",
            "duracao_min": 780, "preco": 87, "preco_fixo": True, "link": "https://exemplo.com",
            "fonte": "Vale", "visto_em": "2026-12-23", "confirmado": False,
        }],
    }],
}


def com_opcao(**mudancas):
    dados = copy.deepcopy(VALIDA)
    dados["rotas"][0]["opcoes"][0].update(mudancas)
    return dados


def test_arquivo_do_projeto_e_valido_e_segue_a_ordem_pedida():
    dados = carregar(RAIZ / "viagens.yaml")
    assert dados["categorias"] == ["aviao", "onibus", "trem"]
    assert dados["destaque"] == "vitoria"
    de_trem = [r["id"] for r in dados["rotas"] if any(o["categoria"] == "trem" for o in r["opcoes"])]
    assert de_trem == ["vitoria"]
    assert {o["categoria"] for r in dados["rotas"] for o in r["opcoes"]} == {"aviao", "onibus", "trem"}


def test_opcao_sem_nota_ganha_nota_vazia_sem_alterar_a_entrada():
    entrada = copy.deepcopy(VALIDA)
    assert validar(entrada)["rotas"][0]["opcoes"][0]["nota"] == ""
    assert entrada == VALIDA


@pytest.mark.parametrize("mudanca, trecho", [
    ({"categoria": "navio"}, "categoria"),
    ({"preco": 0}, "preco"),
    ({"preco": "87"}, "preco"),
    ({"preco": True}, "preco"),
    ({"duracao_min": -1}, "duracao_min"),
    ({"link": "javascript:alert(1)"}, "link"),
    ({"confirmado": "sim"}, "confirmado"),
    ({"visto_em": "ontem"}, "visto_em"),
    ({"nome": ""}, "nome"),
    ({"leitor": "outro"}, "leitor"),
    ({"leitor": "buser"}, "leitor"),
])
def test_recusa_opcao_invalida(mudanca, trecho):
    with pytest.raises(ErroConfig, match=trecho):
        validar(com_opcao(**mudanca))


@pytest.mark.parametrize("dados", [None, {}, {"categorias": ["aviao"], "rotas": []},
                                   {"categorias": ["navio"], "rotas": VALIDA["rotas"]},
                                   {"categorias": ["trem"], "rotas": ["x"]},
                                   {"categorias": ["trem"], "rotas": [{"id": "a"}]}])
def test_recusa_estrutura_invalida(dados):
    with pytest.raises(ErroConfig):
        validar(dados)


def test_gera_site_com_dados(tmp_path):
    saida = tmp_path / "_site"
    assert main(["--config", str(RAIZ / "viagens.yaml"), "--saida", str(saida), "--sem-rede"]) == 0
    dados = json.loads((saida / "viagens.json").read_text(encoding="utf-8"))
    assert (saida / "index.html").exists()
    assert dados["gerado_em"]
    assert dados["rotas"][0]["opcoes"][0]["visto_em"] == "2026-12-23"


def test_config_invalida_devolve_erro_e_nao_gera_site(tmp_path):
    ruim = tmp_path / "ruim.yaml"
    ruim.write_text(yaml.safe_dump(com_opcao(preco=-5)), encoding="utf-8")
    assert main(["--config", str(ruim), "--saida", str(tmp_path / "s"), "--sem-rede"]) == 1
    assert not (tmp_path / "s").exists()


def test_recusa_destaque_que_nao_existe():
    with pytest.raises(ErroConfig, match="destaque"):
        validar({**VALIDA, "destaque": "lua"})


def test_recusa_ids_repetidos():
    with pytest.raises(ErroConfig, match="repetido"):
        validar({**VALIDA, "rotas": VALIDA["rotas"] * 2})


@pytest.mark.parametrize("campo, valor", [
    ("paradas", "Ipatinga"), ("paradas", [""]), ("roteiro", ["dia 1"]), ("roteiro", [{"titulo": "Dia 1"}]),
])
def test_recusa_paradas_ou_roteiro_invalidos(campo, valor):
    dados = copy.deepcopy(VALIDA)
    dados["rotas"][0][campo] = valor
    with pytest.raises(ErroConfig, match="paradas|roteiro"):
        validar(dados)


@pytest.mark.parametrize("foto", [
    "x.jpg", {"arquivo": "fotos/a.jpg"},
    {"arquivo": "../a.jpg", "descricao": "a", "autor": "b", "licenca": "c", "link": "https://exemplo.com"},
])
def test_recusa_foto_sem_credito_ou_fora_da_pasta(foto):
    dados = copy.deepcopy(VALIDA)
    dados["rotas"][0]["foto"] = foto
    with pytest.raises(ErroConfig, match="foto"):
        validar(dados)


def test_todo_destino_tem_foto_no_site():
    for rota in carregar(RAIZ / "viagens.yaml")["rotas"]:
        assert (RAIZ / "site" / rota["foto"]["arquivo"]).stat().st_size > 20_000, rota["id"]
