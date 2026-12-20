"""Modelo de dados de um anúncio de imóvel."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace


@dataclass(frozen=True)
class Imovel:
    fonte: str
    id: str
    titulo: str
    preco: int
    url: str
    tipo: str = ""  # casa | apartamento | terreno | rural | comercial | outro
    cidade: str = ""
    estado: str = ""
    bairro: str = ""
    area: int | None = None  # m²
    quartos: int | None = None
    banheiros: int | None = None
    vagas: int | None = None
    condominio: int | None = None  # por mês
    iptu: int | None = None
    vendedor: str = ""
    tipo_vendedor: str = ""  # "imobiliaria" | "particular" | ""
    foto: str = ""
    favorito: str = ""  # nome do favorito que casou, se houver
    aviso: str = ""  # alerta mostrado no cartão (ágio, repasse...)
    primeiro_visto: str = ""
    ultimo_visto: str = ""
    preco_anterior: int | None = None

    @property
    def chave(self) -> str:
        return f"{self.fonte}:{self.id}"

    @property
    def preco_m2(self) -> int | None:
        return round(self.preco / self.area) if self.area else None

    def com(self, **campos) -> "Imovel":
        return replace(self, **campos)

    def para_dict(self) -> dict:
        return {**asdict(self), "chave": self.chave, "preco_m2": self.preco_m2}
