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


def ano_de(valor) -> int | None:
    """Extrai um ano plausível (1980-2035) de '2019/2020', '2020.0' etc."""
    if valor is None:
        return None
    anos = [int(a) for a in re.findall(r"(?<!\d)(19[89]\d|20[0-3]\d)(?!\d)", str(valor))]
    return max(anos) if anos else None


def slug(texto: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-")
