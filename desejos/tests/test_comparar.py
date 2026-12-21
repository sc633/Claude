from conftest import ler

from buscador import buscape, comparar
from buscador.config import de_dict


def desejo(**campos):
    base = {"nome": "Forma de picolé", "busca": "forma silicone picole palitos"}
    return de_dict({"desejos": [{**base, **campos}]}).desejos[0]


def oferta(nome, preco, loja="Loja"):
    return buscape.Oferta(nome=nome, preco=preco, loja=loja, link="https://x", foto="", fonte="buscape")


def test_palavras_obrigatorias_e_proibidas_tiram_air_fryer():
    d = desejo(precisa=["picolé"], sem=["air fryer"])
    ofertas = buscape.ler_pagina(ler("buscape_picole.html"))
    escolhidas = comparar.escolher(d, ofertas)
    assert escolhidas
    assert all("picol" in o.nome.lower() for o in escolhidas)
    assert not any("air fryer" in o.nome.lower() for o in escolhidas)


def test_ordem_do_mais_barato_e_limite():
    d = desejo()
    ofertas = [oferta(f"Forma silicone picolé palitos {i}", 50 - i) for i in range(10)]
    escolhidas = comparar.escolher(d, ofertas, limite=3)
    assert [o.preco for o in escolhidas] == [41, 42, 43]


def test_pouco_parecido_fica_de_fora():
    d = desejo()
    assert not comparar.combina(d, oferta("Bloco adesivo 250 folhas", 10))
    assert comparar.combina(d, oferta("Forma de Silicone para Picolés com Palito", 10))


def test_plural_conta_como_a_mesma_palavra():
    d = desejo(busca="formas picoles", precisa=["picoles"])
    assert comparar.combina(d, oferta("Forma de picolé", 10))


def test_repetidas_aparecem_uma_vez():
    d = desejo()
    o = oferta("Forma silicone picolé palitos", 20)
    assert len(comparar.escolher(d, [o, o, o])) == 1


def test_faixa_de_preco_do_desejo():
    d = desejo(preco_min=15, preco_max=30)
    nomes = "Forma silicone picolé palitos"
    precos = [o.preco for o in comparar.escolher(d, [oferta(nomes, 10), oferta(nomes, 20), oferta(nomes, 40)])]
    assert precos == [20]


def test_preco_absurdamente_baixo_sai_como_acessorio():
    d = desejo()
    nome = "Forma silicone picolé palitos"
    precos = [o.preco for o in comparar.escolher(d, [oferta(nome, 2), oferta(nome, 30), oferta(nome, 32), oferta(nome, 35)])]
    assert precos == [30, 32, 35]
