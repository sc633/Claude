"""Instagram: posts de lojas via API oficial da Meta (Business Discovery).

Precisa dos segredos IG_TOKEN (token de acesso) e IG_USER_ID (id da sua conta
profissional). Sem eles, a fonte não faz nada.
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from ..modelos import Anuncio
from ..texto import ano_de, normalizar, para_int

NOME = "instagram"
log = logging.getLogger(__name__)
API = "https://graph.facebook.com/v27.0/{usuario}?fields={campos}&access_token={token}"
CAMPOS = (
    "business_discovery.username({conta}){{username,name,biography,website,followers_count,"
    "media.limit({limite}){{id,caption,media_type,media_url,thumbnail_url,permalink,timestamp}}}}"
)
_PRECO = re.compile(r"R\$\s*([\d.]{4,}(?:,\d{2})?)", re.I)
_PRECO_MIL = re.compile(r"(\d{2,3})\s*mil\b(?!\s*km)", re.I)
_KM = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d{4,6}|\d{1,3}\s*mil)\s*km", re.I)
PRECO_MIN, PRECO_MAX = 5_000, 500_000

# Palavras que indicam post de carro. Sem nenhuma delas (ou ano + km), o post é ignorado:
# assim uma conta de roupa ou de outro ramo cadastrada por engano não vira "anúncio".
MARCAS_E_MODELOS = (
    "chevrolet gm fiat volkswagen vw ford renault hyundai toyota honda nissan jeep citroen peugeot kia "
    "mitsubishi chery caoa byd ram bmw audi mercedes volvo land rover suzuki jac "
    "onix prisma celta corsa classic cobalt spin cruze tracker s10 montana agile vectra astra meriva zafira "
    "uno palio siena strada mobi argo cronos toro punto bravo idea doblo fiorino weekend grand linea pulse fastback "
    "gol voyage fox polo virtus saveiro up golf jetta t-cross nivus amarok parati santana "
    "ka fiesta focus ecosport fusion ranger "
    "sandero logan duster kwid clio captur oroch stepway symbol megane fluence "
    "hb20 hb20s creta tucson ix35 i30 azera "
    "corolla etios yaris hilux sw4 civic fit city hr-v wr-v crv "
    "versa march sentra kicks frontier livina "
    "renegade compass c3 c4 aircross 208 2008 307 308 picanto sportage cerato soul "
    "lancer pajero asx l200 tiggo"
).split()
# Nomes que também são palavras comuns (camisa polo, "fit", "city"...): só contam com ano ou km junto.
AMBIGUOS = set("polo up ka fit city grand classic idea soul march weekend gm ram fox golf focus kicks fusion "
               "bravo punto spin agile captur symbol pulse virtus".split())
_FORTES = re.compile(r"\b(" + "|".join(re.escape(m) for m in MARCAS_E_MODELOS if m not in AMBIGUOS) + r")\b")
_FRACOS = re.compile(r"\b(" + "|".join(re.escape(m) for m in AMBIGUOS) + r")\b")
_ANO = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
MIN_POSTS_PARA_JULGAR_CONTA = 5
FRACAO_MIN_DE_CARROS = 0.3


def parece_carro(texto: str) -> bool:
    limpo = normalizar(texto)
    if _FORTES.search(limpo):
        return True
    tem_ano, tem_km = bool(_ANO.search(limpo)), bool(_KM.search(texto))
    if _FRACOS.search(limpo):
        return tem_ano or tem_km
    return tem_ano and tem_km


_NAO_E_PRECO = re.compile(r"(entrada|parcela|sinal|\d+\s*x)\D{0,6}$", re.I)
_VENDIDO = re.compile(r"\b(vendid[oa]s?|reservad[oa]s?|sob consulta)\b")
MAX_DIAS_POST = 45


def preco_da_legenda(texto: str) -> int | None:
    """Preço do carro; valores de entrada, sinal e parcelas não contam."""
    candidatos = []
    for regex, mult in ((_PRECO, 1), (_PRECO_MIL, 1000)):
        for achado in regex.finditer(texto):
            antes = texto[max(0, achado.start() - 20):achado.start()]
            if _NAO_E_PRECO.search(antes):
                continue
            valor = para_int(achado.group(1))
            candidatos.append(valor * mult if valor else None)
    validos = [v for v in candidatos if v and PRECO_MIN <= v <= PRECO_MAX]
    return min(validos) if validos else None


def _post_antigo(post: dict, agora: datetime | None = None) -> bool:
    try:
        quando = datetime.strptime(str(post.get("timestamp") or ""), "%Y-%m-%dT%H:%M:%S%z")
    except ValueError:
        return False
    return (agora or datetime.now(timezone.utc)) - quando > timedelta(days=MAX_DIAS_POST)


def km_da_legenda(texto: str) -> int | None:
    achado = _KM.search(texto)
    if not achado:
        return None
    valor = achado.group(1)
    return para_int(valor) * 1000 if "mil" in valor.lower() else para_int(valor)


def converter(post: dict, loja: str) -> Anuncio | None:
    legenda = str(post.get("caption") or "").strip()
    if _VENDIDO.search(normalizar(legenda)) or _post_antigo(post):
        return None
    preco = preco_da_legenda(legenda)
    if not preco or not parece_carro(legenda) or not post.get("permalink"):
        return None
    primeira = next((l.strip() for l in legenda.splitlines() if l.strip()), legenda)
    foto = post.get("thumbnail_url") if post.get("media_type") == "VIDEO" else post.get("media_url")
    return Anuncio(
        fonte=NOME,
        id=str(post.get("id") or post["permalink"]),
        titulo=primeira[:90],
        preco=preco,
        url=str(post["permalink"]),
        cidade="Sete Lagoas",
        estado="MG",
        ano=ano_de(legenda),
        km=km_da_legenda(legenda),
        versao=legenda[:400],
        vendedor=loja,
        tipo_vendedor="loja",
        foto=str(foto or ""),
    )


_BIO_DE_CARRO = re.compile(
    r"\b(veiculos?|automoveis|automoveis|carros?|seminovos?|multimarcas?|motors?|autos?|concessionaria|"
    r"financiamento|troca|0km)\b"
)
TAMANHO_BIO = 300


def perfil(texto_json: str) -> dict:
    """Bio, site e seguidores da conta; "de_carro" diz se a bio fala de carro."""
    dados = (json.loads(texto_json).get("business_discovery")) or {}
    bio = str(dados.get("biography") or "").strip()
    site = str(dados.get("website") or "").strip()
    if re.match(r"^[a-z][a-z0-9+.-]*:(?!//)", site, re.I):  # javascript:, mailto: etc.
        site = ""
    if site and not site.startswith(("http://", "https://")):
        site = "https://" + site
    return {
        "bio": bio[:TAMANHO_BIO],
        "site": site if site.startswith(("http://", "https://")) else "",
        "seguidores": dados.get("followers_count"),
        "de_carro": bool(_BIO_DE_CARRO.search(normalizar(bio)) or parece_carro(bio)),
    }


def extrair(texto_json: str, loja: str) -> list[Anuncio]:
    dados = json.loads(texto_json)
    posts = (((dados.get("business_discovery") or {}).get("media") or {}).get("data")) or []
    posts = [p for p in posts if isinstance(p, dict)]
    legendas = [str(p.get("caption") or "") for p in posts if p.get("caption")]
    de_carro = sum(parece_carro(l) for l in legendas)
    if len(legendas) >= MIN_POSTS_PARA_JULGAR_CONTA and de_carro < FRACAO_MIN_DE_CARROS * len(legendas):
        log.warning("Instagram de %s ignorado: só %d de %d posts parecem de carro", loja, de_carro, len(legendas))
        return []
    return [a for a in (converter(p, loja) for p in posts) if a]


# Códigos de erro da Meta que valem para o aplicativo inteiro, e não para uma conta.
RECUSAS_GERAIS = {
    "190": "token do Instagram vencido ou inválido, gere outro",
    "10": "token do Instagram sem permissão",
    "200": "aplicativo bloqueado pela Meta, confirme a conta em developers.facebook.com",
    "4": "limite de pedidos da Meta atingido",
}


def _recusa_geral(erro: str) -> str:
    achado = re.search(r'"code":(\d+)', erro.replace(" ", ""))
    return RECUSAS_GERAIS.get(achado.group(1), "") if achado else ""


def coletar_com_perfis(cliente, opcoes: dict, debug) -> tuple[list[Anuncio], dict[str, dict]]:
    """Anúncios dos posts e o perfil (bio, site) de cada conta, por @ da conta."""
    # Segredo colado no GitHub costuma vir com espaço ou quebra de linha no fim ("Malformed access token").
    token = "".join((os.environ.get("IG_TOKEN") or "").split())
    usuario = "".join((os.environ.get("IG_USER_ID") or "").split())
    if not token or not usuario:
        log.info("Instagram sem token (segredos IG_TOKEN/IG_USER_ID): pulando")
        return [], {}
    anuncios: list[Anuncio] = []
    perfis: dict[str, dict] = {}
    falhas: list[Exception] = []
    contas = opcoes.get("contas") or []
    for conta in contas:
        campos = CAMPOS.format(conta=conta["instagram"], limite=int(opcoes.get("posts_por_conta", 25)))
        url = API.format(usuario=usuario, campos=quote(campos, safe="(){},."), token=token)
        try:
            resposta = cliente.get(url)
            perfis[conta["instagram"]] = perfil(resposta)
            achados = extrair(resposta, conta["nome"])
        except Exception as erro:  # conta pessoal, inexistente ou sem permissão
            motivo = _recusa_geral(str(erro))
            if motivo:  # vale para todas as contas: insistir só piora o bloqueio da Meta
                raise RuntimeError(f"{motivo}: {erro}") from erro
            log.warning("Instagram @%s ignorado: %s", conta["instagram"], erro)
            falhas.append(erro)
            continue
        log.info("Instagram @%s: %d anúncios, site na bio: %s", conta["instagram"], len(achados),
                 perfis[conta["instagram"]]["site"] or "nenhum")
        anuncios.extend(achados)
    if contas and len(falhas) == len(contas):
        raise RuntimeError(f"nenhuma conta do Instagram respondeu: {falhas[0]}")
    return anuncios, perfis


def coletar(cliente, opcoes: dict, debug) -> list[Anuncio]:
    return coletar_com_perfis(cliente, opcoes, debug)[0]
