from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

StatusPedido = Literal["aguardando_pagamento", "pago", "enviado", "entregue", "cancelado"]


class ItemEntrada(BaseModel):
    opcao_id: int = Field(ge=1, description="Id da opção (tamanho + condição) escolhida")
    quantidade: int = Field(ge=1, le=99)


class PedidoEntrada(BaseModel):
    """Itens da sacola. Preço e total NUNCA vêm do cliente: o servidor calcula."""

    itens: list[ItemEntrada] = Field(min_length=1, max_length=50)

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"itens": [{"opcao_id": 3, "quantidade": 1},
                                                   {"opcao_id": 9, "quantidade": 2}]}]}
    )

    @field_validator("itens")
    @classmethod
    def _sem_opcao_repetida(cls, itens: list[ItemEntrada]) -> list[ItemEntrada]:
        vistos: set[int] = set()
        for item in itens:
            if item.opcao_id in vistos:
                raise ValueError(
                    f"a opção {item.opcao_id} aparece mais de uma vez; some as quantidades em um único item"
                )
            vistos.add(item.opcao_id)
        return itens


class StatusEntrada(BaseModel):
    status: StatusPedido

    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "pago"}]})


class ItemPedidoSaida(BaseModel):
    opcao_id: int
    produto_id: int
    nome: str
    marca: str
    imagem_url: str | None
    tamanho: str
    condicao: str
    quantidade: int
    preco_unitario: Decimal  # preço da hora da compra
    subtotal: Decimal


class PedidoSaida(BaseModel):
    id: int
    status: StatusPedido
    valor_total: Decimal
    criado_em: datetime
    itens: list[ItemPedidoSaida]

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{
                "id": 4, "status": "aguardando_pagamento", "valor_total": "2030.00",
                "criado_em": "2026-12-03T14:30:00Z",
                "itens": [{"opcao_id": 3, "produto_id": 2, "nome": "Jaqueta corta-vento", "marca": "VELA",
                           "imagem_url": None, "tamanho": "M", "condicao": "usado", "quantidade": 1,
                           "preco_unitario": "1250.00", "subtotal": "1250.00"}],
            }]
        }
    )


class PedidoAdminSaida(PedidoSaida):
    cliente_id: int
    cliente_nome: str
    cliente_email: str


class PedidoPagina(BaseModel):
    itens: list[PedidoAdminSaida]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
