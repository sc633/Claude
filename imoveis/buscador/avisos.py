"""Avisos nos anúncios suspeitos: ágio/repasse de financiamento e documentação irregular.

Nesses anúncios o preço costuma ser só o ágio (o que o vendedor já pagou), não o valor do
imóvel: quem compra assume o saldo do financiamento. O site mostra o aviso no cartão,
nada é escondido, e o anúncio fica fora da comparação com a média do bairro.
"""
from __future__ import annotations

import re

from .modelos import Imovel
from .texto import normalizar

REPASSE = ("Pode ser ágio ou repasse de financiamento: o preço pode ser só o que o vendedor "
           "já pagou. Pergunte o saldo devedor antes de comparar.")
_PALAVRAS_REPASSE = re.compile(
    r"\b(agio|repasse|repasso|cessao de direitos?)\b"
    # "apartamento financiado", "financiado pela Caixa"; "pode ser financiada" é o contrário
    r"|\b(apartamento|apto|casa|imovel) financiad[oa]\b|\bfinanciad[oa] (pel[oa]|na|no)\b"
    r"|\b(passo|transfiro|repasso) (o |meu |um )?financiamento\b"
    r"|\bassum\w* (o |as |um )?(financiamento|parcelas?|saldo)\b"
    r"|\bsaldo devedor\b"
)

DOCUMENTACAO = ("O anúncio fala em documentação irregular ou sem financiamento: a simulação "
                "não vale. Peça a matrícula atualizada no cartório antes de negociar.")
_PALAVRAS_DOCUMENTACAO = re.compile(
    r"\bnao (da|aceita|pega|faz|tem) financiamento\b"
    r"|\b(sem|nao tem|nao possui) escritura\b"
    r"|\bcontrato de gaveta\b|\bso (de )?contrato\b|\busucapiao\b"
    r"|\b(lote|casa|imovel|terreno|direito) de posse\b"
    r"|\bdocumentacao (nao|irregular|pendente)\b"
)


def aviso_de(imovel: Imovel) -> str:
    titulo = normalizar(imovel.titulo)
    if _PALAVRAS_DOCUMENTACAO.search(titulo):
        return DOCUMENTACAO
    return REPASSE if _PALAVRAS_REPASSE.search(titulo) else ""
