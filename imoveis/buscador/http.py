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
# Erros que não melhoram repetindo (pedido inválido, token ruim, página inexistente).
ERROS_DEFINITIVOS = {400, 401, 404, 410}
TAMANHO_MOTIVO = 300


class ErroHttp(RuntimeError):
    pass


def sem_segredos(url: str) -> str:
    """Esconde tokens de acesso antes de a URL ir para log ou mensagem de erro."""
    return re.sub(r"(access_token|token|key)=[^&\s\"']+", r"\1=***", url)


def _segredo_fora(texto: str, url: str) -> str:
    """Tira do texto qualquer token que estava na URL (a API às vezes o repete na resposta)."""
    for segredo in re.findall(r"(?:access_token|token|key)=([^&]+)", url):
        texto = texto.replace(segredo, "***")
    return sem_segredos(texto)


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

    def get(self, url: str, parar_em: frozenset[int] = frozenset(), pausa_s: float | None = None, **cabecalhos) -> str:
        """`parar_em`: códigos que, para este site, encerram sem novas tentativas (ex.: 403 da OLX).
        `pausa_s`: espera depois de uma página lida, no lugar da comum."""
        return self._pedir("get", url, parar_em, cabecalhos, pausa_s)

    def post(self, url: str, dados: dict, **cabecalhos) -> str:
        """Envia `dados` como formulário (busca de sites que montam a lista no navegador)."""
        return self._pedir("post", url, frozenset(), cabecalhos, None, data=dados)

    def _pedir(self, metodo: str, url: str, parar_em: frozenset[int], cabecalhos: dict,
               pausa_s: float | None, **corpo) -> str:
        ultimo_erro = None
        for tentativa in range(1, TENTATIVAS + 1):
            try:
                resp = getattr(self._sessao, metodo)(
                    url, headers={**CABECALHOS, **cabecalhos}, timeout=TIMEOUT_S, **corpo
                )
                if resp.status_code in (200, 204):  # 204: deu certo, mas não há nada para mostrar
                    self._pausar(pausa_s=pausa_s)
                    return resp.text
                ultimo_erro = f"HTTP {resp.status_code}"
                if resp.status_code in ERROS_DEFINITIVOS or resp.status_code in parar_em:
                    motivo = _segredo_fora(str(resp.text or "")[:TAMANHO_MOTIVO], url)
                    raise ErroHttp(f"{sem_segredos(url)}: {ultimo_erro} {motivo}".strip())
            except ErroHttp:
                raise
            except Exception as erro:  # rede, TLS, timeout
                ultimo_erro = sem_segredos(f"{type(erro).__name__}: {erro}")
            log.warning("%s %s falhou (%s), tentativa %d", metodo.upper(), sem_segredos(url), ultimo_erro, tentativa)
            self._pausar(fator=tentativa * 3)
        raise ErroHttp(f"{sem_segredos(url)}: {ultimo_erro}")

    def _pausar(self, fator: float = 1.0, pausa_s: float | None = None) -> None:
        pausa = self._pausa_s if pausa_s is None else min(pausa_s, self._pausa_s)
        if pausa > 0:
            time.sleep(pausa * fator + random.uniform(0, min(1.0, pausa)))
