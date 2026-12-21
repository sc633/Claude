"""Modelo de dados de um anúncio."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace


@dataclass(frozen=True)
class Anuncio:
    fonte: str
    id: str
    titulo: str
    preco: int
    url: str
    cidade: str = ""
    estado: str = ""
    ano: int | None = None
    km: int | None = None
    marca: str = ""
    modelo: str = ""
    versao: str = ""
    vendedor: str = ""
    tipo_vendedor: str = ""  # "loja" | "particular" | ""
    foto: str = ""
    favorito: str = ""  # nome do favorito que casou, se houver
    primeiro_visto: str = ""
    ultimo_visto: str = ""
    preco_anterior: int | None = None
    aviso: str = ""  # repasse, preço suspeito ou alerta da loja
    nota: int | None = None  # 1 a 5 (avaliacao.py)
    problemas: str = ""  # problemas comuns do modelo
    opiniao: str = ""  # idade, km, preço e fama do modelo

    @property
    def chave(self) -> str:
        return f"{self.fonte}:{self.id}"

    def com(self, **campos) -> "Anuncio":
        return replace(self, **campos)

    def para_dict(self) -> dict:
        return {**asdict(self), "chave": self.chave}
