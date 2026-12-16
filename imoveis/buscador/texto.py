"""Utilitários de texto: normalização, números em formato BR e tipo de imóvel."""
from __future__ import annotations

import re
import unicodedata

TIPOS = ("casa", "apartamento", "terreno", "rural", "comercial", "outro")

# Palavras que indicam o tipo. Vale a que aparece primeiro no texto:
# "Chácara com casa" é rural, "Casa com 2 salas" é casa.
_PALAVRAS_TIPO = {
    "apartamento": ("apartamento", "apartamentos", "apto", "aptos", "ap", "cobertura", "flat",
                    "kitnet", "kitinete", "quitinete", "studio", "loft"),
    "casa": ("casa", "casas", "sobrado", "geminada", "geminadas", "chale", "bangalo"),
    "terreno": ("terreno", "terrenos", "lote", "lotes", "loteamento"),
    "rural": ("sitio", "sitios", "fazenda", "fazendas", "chacara", "chacaras", "rancho", "haras"),
    "comercial": ("sala", "salas", "loja", "lojas", "galpao", "galpoes", "barracao", "predio",
                  "comercial", "escritorio", "consultorio", "ponto"),
}
_PADRAO_TIPO = re.compile(
    r"(?<![a-z0-9])("
    + "|".join(sorted({p for ps in _PALAVRAS_TIPO.values() for p in ps}, key=len, reverse=True))
    + r")(?![a-z0-9])"
)
_TIPO_DA_PALAVRA = {p: tipo for tipo, ps in _PALAVRAS_TIPO.items() for p in ps}


def normalizar(texto: str | None) -> str:
    """Minúsculas, sem acentos e com espaços simples."""
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto))
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


def para_int(valor) -> int | None:
    """Converte 'R$ 350.000,00', 350000.0, '3' ou '5 ou mais' em int."""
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


def area_de(valor) -> int | None:
    """Área em m²: '120m²', '1.200 m2', '120,5' ou 120 dão um inteiro."""
    if isinstance(valor, (list, tuple)):
        valor = valor[0] if valor else None
    if isinstance(valor, str):
        valor = re.sub(r"m\s*[²2]", "", valor, flags=re.I)
    area = para_int(valor)
    return area if area and area > 0 else None


def tipo_de(*textos) -> str:
    """Tipo do imóvel pelo primeiro texto que tenha uma palavra conhecida; senão 'outro'."""
    for texto in textos:
        achado = _PADRAO_TIPO.search(normalizar(texto))
        if achado:
            return _TIPO_DA_PALAVRA[achado.group(1)]
    return "outro"


def slug(texto: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-")


_NOME_TIPO = {"casa": "Casa", "apartamento": "Apartamento", "terreno": "Lote", "rural": "Sítio/chácara",
              "comercial": "Imóvel comercial", "outro": "Imóvel"}


def titulo_montado(tipo: str, quartos: int | None, area: int | None, bairro: str) -> str:
    """Título para anúncio que veio sem: 'Casa 3 quartos, 110 m² - Centro'."""
    partes = [_NOME_TIPO.get(tipo, "Imóvel")]
    if quartos:
        partes.append(f"{quartos} {'quarto' if quartos == 1 else 'quartos'}")
    texto = " ".join(partes)
    if area:
        texto += f", {area} m²" if quartos else f" {area} m²"
    return f"{texto} - {bairro}" if bairro else texto
