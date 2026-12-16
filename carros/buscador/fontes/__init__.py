"""Registro das fontes de anúncios."""
from . import instagram, lojas, mobiauto, olx, webmotors

FONTES = {m.NOME: m.coletar for m in (webmotors, olx, mobiauto, lojas, instagram)}
