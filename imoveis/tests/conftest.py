import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from buscador.config import de_dict  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def ler(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")


class ClienteFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.urls = []
        self.cabecalhos = []

    def get(self, url, **cabecalhos):
        self.urls.append(url)
        self.cabecalhos.append(cabecalhos)
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


def config_base(**busca):
    return de_dict({
        "busca": {
            "preco_max": 500000, "preco_min": 50000, "tipos": ["casa", "apartamento", "terreno"],
            "quartos_min": 2, "cidades": ["Sete Lagoas"], "palavras_excluir": ["leilao", "aluga"],
            **busca,
        },
        "favoritos": [
            {"nome": "Casa 3+", "tipos": ["casa"], "quartos_min": 3},
            {"nome": "Canaã", "termos": ["canaa"]},
            {"nome": "Lote", "tipos": ["terreno"]},
        ],
        "financiamento": {"entrada_pct": 20, "taxa_anual": 11.5, "prazos": [360]},
        "fontes": {},
    })


@pytest.fixture
def cfg():
    return config_base()
