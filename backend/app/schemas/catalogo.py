from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class EstiloSaida(BaseModel):
    id: int
    nome: str
    model_config = ConfigDict(from_attributes=True)


class TipoPecaSaida(BaseModel):
    id: int
    nome: str
    model_config = ConfigDict(from_attributes=True)


class OpcaoSaida(BaseModel):
    id: int
    tamanho: str
    condicao: str
    preco: Decimal
    estoque: int
    model_config = ConfigDict(from_attributes=True)


class ProdutoResumo(BaseModel):
    """Card do catálogo."""

    id: int
    nome: str
    marca: str
    imagem_url: str | None
    tipo_peca: TipoPecaSaida
    estilos: list[EstiloSaida]
    preco_a_partir: Decimal
    tamanhos_disponiveis: list[str]
    esgotado: bool
    ultima_peca: bool

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{
                "id": 1, "nome": "Bota Tabi", "marca": "ATELIER NORTE",
                "imagem_url": "https://placehold.co/600x750?text=Bota%20Tabi",
                "tipo_peca": {"id": 1, "nome": "Calçados"},
                "estilos": [{"id": 1, "nome": "High Fashion"}, {"id": 2, "nome": "Streetwear"}],
                "preco_a_partir": "2890.00", "tamanhos_disponiveis": ["39"],
                "esgotado": False, "ultima_peca": True,
            }]
        }
    )


class ProdutoDetalhe(ProdutoResumo):
    descricao: str
    opcoes: list[OpcaoSaida]


class ProdutoPagina(BaseModel):
    itens: list[ProdutoResumo]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
