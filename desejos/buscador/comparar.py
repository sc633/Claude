"""Escolhe, entre os resultados da busca, as ofertas que são mesmo o produto desejado."""
from __future__ import annotations

from statistics import median

from .buscape import Oferta
from .config import Desejo, normalizar

PALAVRAS_VAZIAS = {"de", "da", "do", "das", "dos", "com", "para", "pra", "e", "em", "o", "a",
                   "os", "as", "um", "uma", "kit", "c", "p"}
# O dono quer o mesmo produto do link, não parecidos (23/12/2026): exigência alta.
SEMELHANCA_MIN = 0.75
# Desejo com `parecidos: true` (custo-benefício): aceita variações do produto.
SEMELHANCA_PARECIDO = 0.5
# Abaixo desta fração da mediana, quase sempre é acessório ou peça avulsa.
FRACAO_MEDIANA_MIN = 0.35
# Variedade de lojas (pedido em 23/12/2026): no máximo 3 ofertas da mesma loja.
MAX_POR_LOJA = 3
UNIDADES_MAX = 500  # acima disso o número do nome não é quantidade (ex.: "750 ml")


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


def _comeca(palavra: str, opcoes: tuple[str, ...]) -> bool:
    return any(palavra.startswith(o[:5]) for o in opcoes)


def unidades(desejo: Desejo, nome_oferta: str) -> int | None:
    """Quantas unidades a oferta traz, pelo nome: "kit 3 formas 4 cavidades" = 12.

    Sem palavras de unidade (`conta`) no desejo, ou sem número antes delas, não dá para saber.
    """
    if not desejo.conta:
        return None
    palavras = normalizar(nome_oferta).split()
    por_peca, pecas = None, 1
    for i, p in enumerate(palavras):
        seguinte = palavras[i + 1] if i + 1 < len(palavras) else ""
        if p.isdigit() and 0 < int(p) <= UNIDADES_MAX:
            if _comeca(seguinte, desejo.conta) and por_peca is None:
                por_peca = int(p)
            elif _comeca(seguinte, desejo.vezes):
                pecas = max(pecas, int(p))
        elif p == "kit" and seguinte.isdigit() and 0 < int(seguinte) <= UNIDADES_MAX:
            pecas = max(pecas, int(seguinte))
    return por_peca * pecas if por_peca else None


def chave_custo(desejo: Desejo, oferta: Oferta) -> tuple:
    """Ordem do custo-benefício: preço por unidade quando dá para saber; senão, o preço."""
    qtd = unidades(desejo, oferta.nome)
    if desejo.conta:
        return (0, oferta.preco / qtd, oferta.preco) if qtd else (1, oferta.preco, oferta.preco)
    return (0, oferta.preco, oferta.preco)


def _loja_base(loja: str) -> str:
    return loja.split(" (")[0].strip().lower()  # "KaBuM (Loja X)" conta como KaBuM


def combina(desejo: Desejo, oferta: Oferta) -> bool:
    nome = normalizar(oferta.nome)
    # Quantidades e modelos (5 formas, 250 palitos, Tune 520) têm que ser os mesmos,
    # a não ser que o desejo aceite parecidos pelo custo-benefício.
    if not desejo.parecidos and not _numeros(desejo.nome) <= set(nome.split()):
        return False
    if any(not _tem(p, nome) for p in desejo.precisa):
        return False
    if any(p in nome for p in desejo.sem):
        return False
    if desejo.preco_min is not None and oferta.preco < desejo.preco_min:
        return False
    if desejo.preco_max is not None and oferta.preco > desejo.preco_max:
        return False
    minimo = SEMELHANCA_PARECIDO if desejo.parecidos else SEMELHANCA_MIN
    return semelhanca(desejo, oferta.nome) >= minimo


def escolher(desejo: Desejo, ofertas: list[Oferta], limite: int = 8) -> list[Oferta]:
    """Ofertas que combinam, sem repetidas e sem preços absurdamente baixos, pelo custo-benefício,
    com no máximo MAX_POR_LOJA de cada loja para a lista ter variedade."""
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
    por_loja: dict[str, int] = {}
    escolhidas = []
    for oferta in sorted(boas, key=lambda o: chave_custo(desejo, o)):
        loja = _loja_base(oferta.loja)
        if por_loja.get(loja, 0) >= MAX_POR_LOJA:
            continue
        por_loja[loja] = por_loja.get(loja, 0) + 1
        escolhidas.append(oferta)
    return escolhidas[:limite]
