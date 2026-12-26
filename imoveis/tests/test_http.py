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


def test_erro_definitivo_nao_repete_e_mostra_motivo_sem_token():
    class Resp:
        status_code = 400
        text = '{"error":{"message":"Invalid OAuth access token SEGREDO99","code":190}}'

    class Sessao:
        chamadas = 0

        def get(self, *a, **k):
            Sessao.chamadas += 1
            return Resp()

    cliente = http.Cliente(sessao=Sessao(), pausa_s=0)
    with pytest.raises(http.ErroHttp) as erro:
        cliente.get("https://graph.facebook.com/x?access_token=SEGREDO99")
    assert Sessao.chamadas == 1
    assert "Invalid OAuth" in str(erro.value) and "SEGREDO99" not in str(erro.value)




def test_parar_em_encerra_sem_novas_tentativas():
    import pytest
    from buscador.http import Cliente, ErroHttp

    class Resposta:
        status_code, text = 403, "bloqueado"

    class Sessao:
        chamadas = 0

        def get(self, *a, **k):
            Sessao.chamadas += 1
            return Resposta()

    with pytest.raises(ErroHttp):
        Cliente(sessao=Sessao(), pausa_s=0).get("https://www.olx.com.br/x", parar_em=frozenset({403}))
    assert Sessao.chamadas == 1


def test_post_envia_os_dados_e_tenta_de_novo():
    class Sessao:
        enviados = []

        def post(self, url, data, **_):
            Sessao.enviados.append(data)
            return Resp(200, "ok") if len(Sessao.enviados) == 2 else Resp(503)

    assert http.Cliente(Sessao(), pausa_s=0).post("https://x", {"a": 1}) == "ok"
    assert Sessao.enviados == [{"a": 1}, {"a": 1}]
