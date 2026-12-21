"""Nota de 1 a 5, problemas comuns do modelo e opinião curta para cada carro.

A nota parte da confiabilidade do modelo (modelos.yaml) e é ajustada pela idade, pela
quilometragem por ano, pelo preço comparado a carros iguais no site e pelos avisos de repasse.
"""
from __future__ import annotations

import math
from pathlib import Path

import yaml

from . import avisos
from .modelos import Anuncio
from .texto import normalizar

CONFIABILIDADE_PADRAO = 3
KM_ANO_NORMAL = (8_000, 18_000)
KM_ANO_ALTO = 25_000
KM_TOTAL_ALTO = 200_000
KM_ANO_IMPROVAVEL = 1_000  # menos que isso por ano em carro com mais de 2 anos: km errado
IDADE_VELHO = 10
IDADE_MUITO_VELHO = 15
PRECO_BOM, PRECO_CARO = 0.9, 1.1  # fração da mediana de carros iguais
PRECO_SUSPEITO = 0.7  # abaixo disso não é vantagem, é sinal de repasse ou erro
MINIMO_COMPARAVEIS = 3
NOTA_MAXIMA_COM_AVISO = 2


def carregar(caminho: str | Path) -> dict[str, dict]:
    """Devolve {nome normalizado do modelo: {"confiabilidade", "problemas"}}."""
    arquivo = Path(caminho)
    if not arquivo.exists():
        return {}
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8")) or {}
    base: dict[str, dict] = {}
    for item in dados.get("modelos") or []:
        if not isinstance(item, dict):
            continue
        info = {"confiabilidade": int(item.get("confiabilidade") or CONFIABILIDADE_PADRAO),
                "problemas": str(item.get("problemas") or "").strip()}
        for nome in item.get("nomes") or []:
            base[normalizar(str(nome))] = info
    return base


def info_modelo(a: Anuncio, base: dict[str, dict]) -> dict | None:
    palavras = normalizar(a.modelo or a.titulo).split()
    if a.marca and palavras and palavras[0] == normalizar(a.marca):
        palavras = palavras[1:]  # títulos que começam pela marca
    for tamanho in (2, 1):
        chave = " ".join(palavras[:tamanho])
        if len(palavras) >= tamanho and chave in base:
            return base[chave]
    return None


def _ajuste_km(km: int | None, idade: int) -> tuple[float, str]:
    if not km:
        return 0, "Km não informado: pergunte e confira no painel e nas revisões."
    por_ano = km / max(idade, 1)
    if idade > 2 and por_ano < KM_ANO_IMPROVAVEL:
        return 0, f"Km informado ({km:,}) parece errado para a idade: confira no painel e nas revisões.".replace(",", ".")
    texto = f"Rodou {km // 1000} mil km em {idade} ano{'s' if idade != 1 else ''} ({por_ano / 1000:.0f} mil/ano"
    if por_ano < KM_ANO_NORMAL[0]:
        ajuste, texto = 0.5, texto + ", pouco rodado)."
    elif por_ano <= KM_ANO_NORMAL[1]:
        ajuste, texto = 0, texto + ", uso normal)."
    elif por_ano <= KM_ANO_ALTO:
        ajuste, texto = -0.5, texto + ", acima da média)."
    else:
        ajuste, texto = -1, texto + ", muito rodado: desconfie se for barato)."
    if km > KM_TOTAL_ALTO:
        ajuste -= 0.5
        texto += " Passou de 200 mil km: suspensão, embreagem e motor merecem atenção."
    return ajuste, texto


def _ajuste_idade(idade: int) -> tuple[float, str]:
    if idade > IDADE_MUITO_VELHO:
        return -1, "Carro com mais de 15 anos: borrachas, parte elétrica e ferrugem pesam."
    if idade > IDADE_VELHO:
        return -0.5, "Já passou dos 10 anos: conte com gastos de manutenção."
    return 0, ""


def _ajuste_preco(a: Anuncio, medianas: dict[tuple, float]) -> tuple[float, str]:
    mediana = medianas.get(avisos._grupo(a))
    if not mediana:
        return 0, ""
    razao = a.preco / mediana
    if razao < PRECO_SUSPEITO:
        return -1, f"Preço {round((1 - razao) * 100)}% abaixo de carros iguais: bom demais para ser verdade. Pode ser repasse, só a entrada ou problema escondido."
    if razao <= PRECO_BOM:
        return 0.5, f"Preço {round((1 - razao) * 100)}% abaixo de carros iguais no site."
    if razao >= PRECO_CARO:
        return -0.5, f"Preço {round((razao - 1) * 100)}% acima de carros iguais no site: dá para negociar."
    return 0, "Preço na média de carros iguais no site."


def _frase_modelo(confiabilidade: int) -> str:
    if confiabilidade >= 5:
        return "Modelo com fama de durar muito."
    if confiabilidade == 4:
        return "Modelo de mecânica confiável e manutenção em conta."
    if confiabilidade <= 2:
        return "Modelo que exige dono cuidadoso e reserva para manutenção."
    return ""


def avaliar(a: Anuncio, base: dict[str, dict], medianas: dict[tuple, float], ano_atual: int) -> Anuncio:
    info = info_modelo(a, base)
    confiabilidade = info["confiabilidade"] if info else CONFIABILIDADE_PADRAO
    idade = max(ano_atual - a.ano, 0) if a.ano else 0
    partes = [_ajuste_km(a.km, idade) if a.ano else (0, ""), _ajuste_idade(idade), _ajuste_preco(a, medianas)]
    nota = confiabilidade + sum(p[0] for p in partes)
    frases = [_frase_modelo(confiabilidade), *(p[1] for p in partes)]
    if a.aviso:
        nota = min(nota, NOTA_MAXIMA_COM_AVISO)
        frases.append("Nota limitada por suspeita de repasse ou preço que é só a entrada.")
    nota_final = max(1, min(5, math.ceil(nota - 0.5)))  # metade arredonda para baixo
    return a.com(nota=nota_final, problemas=info["problemas"] if info else "",
                 opiniao=" ".join(f for f in frases if f))


def avaliar_todos(anuncios: list[Anuncio], base: dict[str, dict], ano_atual: int) -> list[Anuncio]:
    medianas = avisos.medianas(anuncios, MINIMO_COMPARAVEIS)
    return [avaliar(a, base, medianas, ano_atual) for a in anuncios]
