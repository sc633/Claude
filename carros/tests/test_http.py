import pytest

from buscador import http


class Resp:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text


class Sessao:
    def __init__(self, respostas):
        self.respostas = list(respostas)

    def get(self, *_, **__):
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def test_get_tenta_de_novo_e_retorna_texto():
    cliente = http.Cliente(Sessao([Resp(503), TimeoutError("t"), Resp(200, "ok")]), pausa_s=0)
    assert cliente.get("https://x") == "ok"


def test_get_desiste_apos_tentativas():
    cliente = http.Cliente(Sessao([Resp(403)] * http.TENTATIVAS), pausa_s=0)
    with pytest.raises(http.ErroHttp, match="HTTP 403"):
        cliente.get("https://x")
