"""Cliente HTTP com cara de navegador, retentativas e pausa entre requisições."""
from __future__ import annotations

import logging
import random
import re
import time

log = logging.getLogger(__name__)

CABECALHOS = {
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
}
TENTATIVAS = 4
PAUSA_BASE_S = 5.0
TIMEOUT_S = 30


class ErroHttp(RuntimeError):
    pass


def sem_segredos(url: str) -> str:
    """Esconde tokens de acesso antes de a URL ir para log ou mensagem de erro."""
    return re.sub(r"(access_token|token|key)=[^&]+", r"\1=***", url)


def _sessao():
    try:
        from curl_cffi import requests as cffi

        return cffi.Session(impersonate="chrome")
    except ImportError:  # pragma: no cover - fallback sem curl_cffi
        import requests

        sessao = requests.Session()
        sessao.headers["User-Agent"] = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
        )
        return sessao


class Cliente:
    def __init__(self, sessao=None, pausa_s: float = PAUSA_BASE_S):
        self._sessao = sessao or _sessao()
        self._pausa_s = pausa_s

    def get(self, url: str, **cabecalhos) -> str:
        ultimo_erro = None
        for tentativa in range(1, TENTATIVAS + 1):
            try:
                resp = self._sessao.get(
                    url, headers={**CABECALHOS, **cabecalhos}, timeout=TIMEOUT_S
                )
                if resp.status_code == 200:
                    self._pausar()
                    return resp.text
                ultimo_erro = f"HTTP {resp.status_code}"
            except Exception as erro:  # rede, TLS, timeout
                ultimo_erro = sem_segredos(f"{type(erro).__name__}: {erro}")
            log.warning("GET %s falhou (%s), tentativa %d", sem_segredos(url), ultimo_erro, tentativa)
            self._pausar(fator=tentativa * 3)
        raise ErroHttp(f"{sem_segredos(url)}: {ultimo_erro}")

    def _pausar(self, fator: float = 1.0) -> None:
        if self._pausa_s > 0:
            time.sleep(self._pausa_s * fator + random.uniform(0, 1))
