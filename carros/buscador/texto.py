"""Utilitários de texto: normalização e conversão de números em formato BR."""
from __future__ import annotations

import re
import unicodedata


def normalizar(texto: str | None) -> str:
    """Minúsculas, sem acentos e com espaços simples."""
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto))
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


def para_int(valor) -> int | None:
    """Converte '85.000 km', 'R$ 45.900,00', 45900.0 ou '2015' em int."""
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return int(valor)
    texto = re.sub(r"[^\d.,]", "", str(valor))
    if re.fullmatch(r"\d+\.\d{1,2}", texto):  # ponto decimal: "55900.00"
        return int(float(texto))
    texto = re.sub(r",\d{1,2}$", "", texto)  # vírgula decimal: "45.900,00"
    digitos = re.sub(r"\D", "", texto)
    return int(digitos) if digitos else None


_ANO = r"(19[89]\d|20[0-3]\d)"
_ANO_MODELO = re.compile(rf"(?<!\d){_ANO}\s*/\s*{_ANO}(?!\d)")
_ANO_DE_DOCUMENTO = re.compile(rf"(ipva|licenciad\w*|licenciamento|emplacad\w*)\D{{0,12}}{_ANO}", re.I)


def ano_de(valor) -> int | None:
    """Ano do modelo: '2015/2016' dá 2016; ignora 'IPVA 2026'; senão, o primeiro ano do texto."""
    if valor is None:
        return None
    texto = _ANO_DE_DOCUMENTO.sub(" ", str(valor))
    par = _ANO_MODELO.search(texto)
    if par:
        return int(par.group(2))
    achado = re.search(rf"(?<!\d){_ANO}(?!\d)", texto)
    return int(achado.group(1)) if achado else None


def slug(texto: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-")
