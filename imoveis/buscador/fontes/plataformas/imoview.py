"""Imoview, da Universal Software (Alterosa): a página pede a lista em JSON por POST em `imoveis/ajax/`."""
from __future__ import annotations

import json
from urllib.parse import urljoin

from ...modelos import Imovel
from ...texto import area_de, para_int, tipo_de, titulo_montado
from . import prefixo_id

FONTE = "imobiliarias"
PAGINAS_MAX = 60  # o site devolve 20 imóveis por página; a Aloysio tem 30 páginas
TIPOS_PELA_AREA_DO_LOTE = {"terreno", "rural"}
# O mesmo pedido que a página faz ao abrir a busca de venda sem nenhum filtro.
_PEDIDO = {
    "finalidade": "venda", "codigounidade": "", "codigosimoveis": "", "codigoTipo][codigo": "", "codigocidade": 0,
    "codigoregiao": 0, "codigosbairros": 0, "endereco": 0, "numeroquartos": 0, "numerovagas": 0, "numerobanhos": 0,
    "numerosuite": 0, "numerovaranda": 0, "numeroelevador": 0, "valorde": 0, "valorate": 0, "areade": 0, "areaate": 0,
    "extras": 0, "destaque": 0, "opcaoimovel": 4, "retornomapa": "false", "numeroregistros": 20, "ordenacao": "",
    "codigocondominio": "0",
}


class RespostaInesperada(ValueError):
    pass


def _pedido(pagina: int) -> dict:
    return {f"imovel[{campo}]": valor for campo, valor in
            {**_PEDIDO, "numeropagina": pagina, "pagina": pagina}.items()}


def _tipo(item: dict) -> str:
    nome = str(item.get("tipo") or "")
    if nome.lower() == "residencial":  # é como a Alterosa cadastra parte das casas
        achado = tipo_de(str(item.get("titulo") or "").replace("-", " "))
        return "casa" if achado == "outro" else achado
    return tipo_de(nome)


def _titulo(slug: str, tipo: str, quartos: int | None, area: int | None, bairro: str) -> str:
    """O endereço traz o título sem acentos; o automático ("...-a-venda-...") é trocado por um montado."""
    if not slug or "-a-venda" in slug:
        return titulo_montado(tipo, quartos, area, bairro)
    return slug.split("--")[0].replace("-", " ").strip().capitalize()


def converter(item: dict, base: str, vendedor: str, cidade_padrao: str) -> Imovel | None:
    preco, codigo = para_int(item.get("valor")), item.get("codigo")
    if not preco or not codigo or str(item.get("finalidade") or "").lower() != "venda":
        return None
    slug, tipo = str(item.get("titulo") or ""), _tipo(item)
    bairro = " ".join(str(item.get("bairro") or "").split())
    bairro = bairro.title() if bairro.isupper() else bairro
    interna, lote = area_de(item.get("areainterna")), area_de(item.get("arealote"))
    area = (lote or interna) if tipo in TIPOS_PELA_AREA_DO_LOTE else interna
    quartos = para_int(item.get("numeroquartos")) or None  # "0" é campo não preenchido
    return Imovel(
        fonte=FONTE,
        id=f"{prefixo_id(base)}-{codigo}",
        titulo=_titulo(slug, tipo, quartos, area, bairro),
        preco=preco,
        url=urljoin(base, f"/imovel/{slug or 'imovel'}/{codigo}"),
        tipo=tipo,
        cidade=str(item.get("cidade") or cidade_padrao),
        estado=str(item.get("estado") or ""),
        bairro=bairro,
        area=area,
        quartos=quartos,
        banheiros=para_int(item.get("numerobanhos")) or None,
        vagas=para_int(item.get("numerovagas")) or None,
        condominio=para_int(item.get("valorcondominio")) or None,
        vendedor=vendedor,
        tipo_vendedor="imobiliaria",
        foto=str(item.get("urlfotoprincipalp") or ""),
    )


def _ler(resposta: str, base: str) -> tuple[list[dict], int]:
    try:
        dados = json.loads(resposta)
        return list(dados["lista"] or []), int(dados.get("quantidade") or 0)
    except (ValueError, KeyError, TypeError) as erro:
        raise RespostaInesperada(f"{base}: a lista não veio no formato esperado (site mudou?)") from erro


def coletar(cliente, entrada: dict, debug) -> list[Imovel]:
    base = entrada["url"]
    vendedor, cidade = entrada.get("vendedor") or prefixo_id(base), entrada.get("cidade", "Sete Lagoas")
    itens: dict = {}
    for pagina in range(1, PAGINAS_MAX + 1):
        resposta = cliente.post(urljoin(base, "/imoveis/ajax/"), _pedido(pagina),
                                **{"X-Requested-With": "XMLHttpRequest", "Referer": base})
        if pagina == 1:
            debug(f"imoview-{prefixo_id(base)}.json", resposta)
        lista, total = _ler(resposta, base)
        novos = {i["codigo"]: i for i in lista if i.get("codigo") not in itens}
        itens = {**itens, **novos}
        if not novos or len(itens) >= total:
            break
    return [i for i in (converter(item, base, vendedor, cidade) for item in itens.values()) if i]
