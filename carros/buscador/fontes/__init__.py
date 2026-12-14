"""Registro das fontes de anúncios."""
from . import instagram, lojas, olx, webmotors

FONTES = {m.NOME: m.coletar for m in (webmotors, olx, lojas, instagram)}
