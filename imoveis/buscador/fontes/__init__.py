"""Registro das fontes de anúncios."""
from functools import partial

from . import grupozap, imobiliarias, olx

FONTES = {
    olx.NOME: olx.coletar,
    "zap": partial(grupozap.coletar, "zap"),
    "vivareal": partial(grupozap.coletar, "vivareal"),
    imobiliarias.NOME: imobiliarias.coletar,
}
