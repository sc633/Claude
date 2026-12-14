import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from buscador.config import de_dict  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def ler(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")


@pytest.fixture
def cfg():
    return de_dict({
        "busca": {
            "preco_max": 60000, "preco_min": 12000, "ano_min": 2008, "km_max": 180000,
            "cidades": ["Sete Lagoas"], "palavras_excluir": ["leilao", "sinistro"],
        },
        "favoritos": [
            {"nome": "Civic", "termos": ["civic"]},
            {"nome": "Gol", "termos": ["gol"]},
            {"nome": "Renault (outros)", "termos": ["renault"]},
        ],
        "financiamento": {"entrada": 25000, "taxa_mensal": 1.99, "prazos": [36, 48]},
        "fontes": {},
    })
