import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

FIXTURES = Path(__file__).parent / "fixtures"


def ler(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")


class ClienteFalso:
    def __init__(self, respostas, padrao=None):
        self.respostas = list(respostas)
        self.urls = []
        self.padrao = padrao  # resposta quando as preparadas acabam (ex.: página vazia)

    def get(self, url, **_cabecalhos):
        self.urls.append(url)
        if not self.respostas and self.padrao is not None:
            return self.padrao
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta
