from buscador import avaliacao
from buscador.modelos import Anuncio

BASE = {"civic": {"confiabilidade": 5, "problemas": "Coxins."},
        "onix": {"confiabilidade": 4, "problemas": "Embreagem."},
        "c4": {"confiabilidade": 2, "problemas": "Câmbio AL4."}}


def _a(modelo="Onix LT 1.0", ano=2018, km=90_000, preco=50_000, aviso="", marca="Chevrolet", i="1"):
    return Anuncio(fonte="olx", id=i, titulo=f"{marca} {modelo}", preco=preco, url="u",
                   marca=marca, modelo=modelo, ano=ano, km=km, aviso=aviso)


def test_carro_confiavel_com_uso_normal_ganha_nota_do_modelo():
    a = avaliacao.avaliar(_a(), BASE, {}, 2026)
    assert a.nota == 4
    assert a.problemas == "Embreagem."
    assert "uso normal" in a.opiniao


def test_muito_rodado_e_velho_perde_nota():
    a = avaliacao.avaliar(_a(ano=2008, km=330_000), BASE, {}, 2026)
    assert a.nota == 2  # 4 do modelo - 0,5 (km/ano) - 0,5 (200 mil) - 1 (idade)
    assert "200 mil km" in a.opiniao and "15 anos" in a.opiniao


def test_pouco_rodado_e_barato_sobe_sem_passar_de_5():
    lista = [_a(modelo="Civic LXR", marca="Honda", preco=p, i=str(p)) for p in (60_000, 61_000, 62_000)]
    lista.append(_a(modelo="Civic LXR", marca="Honda", preco=54_000, km=30_000, i="barato"))
    notas = {a.id: a for a in avaliacao.avaliar_todos(lista, BASE, 2026)}
    assert notas["barato"].nota == 5
    assert "abaixo de carros iguais" in notas["barato"].opiniao


def test_aviso_de_repasse_limita_a_nota():
    a = avaliacao.avaliar(_a(modelo="Civic", marca="Honda", aviso="repasse"), BASE, {}, 2026)
    assert a.nota == 2
    assert "repasse" in a.opiniao


def test_modelo_desconhecido_usa_nota_media_e_sem_problemas():
    a = avaliacao.avaliar(_a(modelo="Fusquinha Turbo", marca="X"), BASE, {}, 2026)
    assert a.nota == 3 and a.problemas == ""


def test_titulo_que_comeca_pela_marca_e_reconhecido():
    a = avaliacao.avaliar(_a(modelo="Citroen C4 Pallas", marca="Citroen"), BASE, {}, 2026)
    assert a.problemas == "Câmbio AL4."


def test_km_nao_informado_vira_dica():
    a = avaliacao.avaliar(_a(km=None), BASE, {}, 2026)
    assert "Km não informado" in a.opiniao


def test_carrega_yaml_do_projeto():
    base = avaliacao.carregar("modelos.yaml")
    assert base["onix"]["confiabilidade"] == 4
    assert base["up!"]["problemas"]
    assert avaliacao.carregar("nao-existe.yaml") == {}


def test_preco_bom_demais_derruba_a_nota():
    lista = [_a(preco=p, i=str(p)) for p in (50_000, 51_000, 52_000)] + [_a(preco=28_000, i="suspeito")]
    a = {x.id: x for x in avaliacao.avaliar_todos(lista, BASE, 2026)}["suspeito"]
    assert a.nota == 3 and "bom demais" in a.opiniao


def test_km_impossivel_nao_vira_bonus():
    a = avaliacao.avaliar(_a(modelo="Civic", marca="Honda", ano=2008, km=300), BASE, {}, 2026)
    assert "parece errado" in a.opiniao
    assert a.nota == 4  # 5 do modelo - 1 pela idade, sem bônus de pouco rodado


def test_meio_ponto_arredonda_para_baixo():
    a = avaliacao.avaliar(_a(km=20_000, ano=2024), BASE, {}, 2026)  # 4 + 0,5 (pouco rodado)
    assert a.nota == 4
