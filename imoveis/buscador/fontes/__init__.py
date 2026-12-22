"""Registro das fontes de anúncios."""
from functools import partial

from . import chavesnamao, grupozap, imobiliarias, olx

FONTES = {
    olx.NOME: olx.coletar,
    "zap": partial(grupozap.coletar, "zap"),
    "vivareal": partial(grupozap.coletar, "vivareal"),
    chavesnamao.NOME: chavesnamao.coletar,
    imobiliarias.NOME: imobiliarias.coletar,
}
