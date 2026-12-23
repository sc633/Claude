"""Escolhe, entre os resultados da busca, as ofertas que são mesmo o produto desejado."""
from __future__ import annotations

from statistics import median

from .buscape import Oferta
from .config import Desejo, normalizar

PALAVRAS_VAZIAS = {"de", "da", "do", "das", "dos", "com", "para", "pra", "e", "em", "o", "a",
                   "os", "as", "um", "uma", "kit", "c", "p"}
# O dono quer o mesmo produto do link, não parecidos (23/12/2026): exigência alta.
SEMELHANCA_MIN = 0.75
# Abaixo desta fração da mediana, quase sempre é acessório ou peça avulsa.
FRACAO_MEDIANA_MIN = 0.35


def _palavras(texto: str) -> list[str]:
    return [p for p in normalizar(texto).split() if p not in PALAVRAS_VAZIAS and (len(p) > 1 or p.isdigit())]


def _tem(palavra: str, nome: str) -> bool:
    """A palavra (ou o singular dela) aparece no nome normalizado."""
    raiz = palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra
    return raiz in nome


def semelhanca(desejo: Desejo, nome_oferta: str) -> float:
    palavras = _palavras(desejo.busca)
    if not palavras:
        return 0.0
    nome = normalizar(nome_oferta)
    return sum(_tem(p, nome) for p in palavras) / len(palavras)


def _numeros(texto: str) -> set[str]:
    return {p for p in normalizar(texto).split() if p.isdigit()}


def combina(desejo: Desejo, oferta: Oferta) -> bool:
    nome = normalizar(oferta.nome)
    # Quantidades e modelos (5 formas, 250 palitos, Tune 520) têm que ser os mesmos.
    if not _numeros(desejo.nome) <= set(nome.split()):
        return False
    if any(not _tem(p, nome) for p in desejo.precisa):
        return False
    if any(p in nome for p in desejo.sem):
        return False
    if desejo.preco_min is not None and oferta.preco < desejo.preco_min:
        return False
    if desejo.preco_max is not None and oferta.preco > desejo.preco_max:
        return False
    return semelhanca(desejo, oferta.nome) >= SEMELHANCA_MIN


def escolher(desejo: Desejo, ofertas: list[Oferta], limite: int = 8) -> list[Oferta]:
    """Ofertas que combinam, sem repetidas e sem preços absurdamente baixos, da mais barata à mais cara."""
    vistas: set[tuple] = set()
    boas: list[Oferta] = []
    for oferta in ofertas:
        chave = (normalizar(oferta.nome), oferta.preco, oferta.loja)
        if chave in vistas or not combina(desejo, oferta):
            continue
        vistas.add(chave)
        boas.append(oferta)
    if len(boas) >= 3 and desejo.preco_min is None:
        piso = median(o.preco for o in boas) * FRACAO_MEDIANA_MIN
        boas = [o for o in boas if o.preco >= piso]
    return sorted(boas, key=lambda o: o.preco)[:limite]
