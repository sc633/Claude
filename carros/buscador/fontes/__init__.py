"""Registro das fontes de anúncios."""
from . import lojas, olx, webmotors

FONTES = {m.NOME: m.coletar for m in (webmotors, olx, lojas)}
