import re
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.catalogo import OpcaoSaida


# ------------------------------------------------------------- categorias
class CategoriaEntrada(BaseModel):
    nome: str = Field(min_length=2, max_length=60)

    model_config = ConfigDict(json_schema_extra={"examples": [{"nome": "Streetwear"}]})

    @field_validator("nome")
    @classmethod
    def _limpar(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("o nome precisa ter pelo menos 2 caracteres")
        return v


class CategoriaAtualizar(CategoriaEntrada):
    ativo: bool = True

    model_config = ConfigDict(json_schema_extra={"examples": [{"nome": "Streetwear", "ativo": True}]})


class CategoriaAdminSaida(BaseModel):
    id: int
    nome: str
    ativo: bool
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------- opções
class OpcaoEntrada(BaseModel):
    tamanho: str = Field(min_length=1, max_length=10, description="Ex.: P, M, 42, ÚNICO")
    condicao: Literal["novo", "usado"]
    preco: Decimal = Field(gt=0, max_digits=10, decimal_places=2, description="Maior que zero")
    estoque: int = Field(ge=0, le=100000, description="Zero ou mais. Peça única = 1")

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"tamanho": "M", "condicao": "usado", "preco": "1250.00", "estoque": 1}]}
    )

    @field_validator("tamanho")
    @classmethod
    def _tamanho(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("informe o tamanho")
        return v


class OpcaoAtualizar(BaseModel):
    """Só preço e estoque mudam: tamanho e condição são a identidade da opção."""

    preco: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    estoque: int = Field(ge=0, le=100000)

    model_config = ConfigDict(json_schema_extra={"examples": [{"preco": "1190.00", "estoque": 2}]})


# -------------------------------------------------------------- produtos
class _ProdutoBase(BaseModel):
    nome: str = Field(min_length=2, max_length=160)
    marca: str = Field(min_length=1, max_length=80)
    descricao: str = Field(default="", max_length=5000)
    imagem_url: str | None = Field(default=None, description="URL http(s) da foto ou caminho de arquivo do próprio site (ex.: /produtos/bota-tabi.jpg)")
    tipo_peca_id: int = Field(ge=1)
    estilo_ids: list[int] = Field(default_factory=list, max_length=10)

    @field_validator("nome", "marca")
    @classmethod
    def _sem_espacos_nas_pontas(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("não pode ficar em branco")
        return v

    @field_validator("imagem_url")
    @classmethod
    def _url(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if not v:
            return None
        # Aceita URL http(s) ou um caminho do próprio site (/pasta/arquivo.ext).
        # "//host" (protocolo relativo) e ".." ficam de fora de propósito.
        url_ok = re.fullmatch(r"https?://\S+", v, re.IGNORECASE)
        caminho_ok = re.fullmatch(r"/(?!/)[\w\-./]+", v) and ".." not in v
        if len(v) > 500 or not (url_ok or caminho_ok):
            raise ValueError("deve ser uma URL http(s) ou um caminho como /produtos/foto.jpg, com até 500 caracteres")
        return v

    @field_validator("estilo_ids")
    @classmethod
    def _estilos_sem_repeticao(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v):
            raise ValueError("há estilos repetidos")
        if any(i < 1 for i in v):
            raise ValueError("ids de estilo devem ser positivos")
        return v


class ProdutoEntrada(_ProdutoBase):
    opcoes: list[OpcaoEntrada] = Field(min_length=1, max_length=40)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{
                "nome": "Bota Tabi", "marca": "ATELIER NORTE", "descricao": "Bota de bico dividido.",
                "imagem_url": "https://placehold.co/600x750?text=Bota%20Tabi", "tipo_peca_id": 1,
                "estilo_ids": [1, 2],
                "opcoes": [{"tamanho": "39", "condicao": "usado", "preco": "2890.00", "estoque": 1}],
            }]
        }
    )

    @field_validator("opcoes")
    @classmethod
    def _sem_opcao_repetida(cls, v: list[OpcaoEntrada]) -> list[OpcaoEntrada]:
        vistos = set()
        for o in v:
            chave = (o.tamanho, o.condicao)
            if chave in vistos:
                raise ValueError(f"a combinação {o.tamanho} / {o.condicao} aparece mais de uma vez")
            vistos.add(chave)
        return v


class ProdutoAtualizar(_ProdutoBase):
    ativo: bool = True


class ProdutoAdminSaida(BaseModel):
    id: int
    nome: str
    marca: str
    descricao: str
    imagem_url: str | None
    ativo: bool
    tipo_peca: CategoriaAdminSaida
    estilos: list[CategoriaAdminSaida]
    opcoes: list[OpcaoSaida]
    estoque_total: int
    criado_em: datetime


class ProdutoAdminResumo(BaseModel):
    id: int
    nome: str
    marca: str
    imagem_url: str | None
    ativo: bool
    tipo_peca: CategoriaAdminSaida
    estilos: list[CategoriaAdminSaida]
    n_opcoes: int
    estoque_total: int


class ProdutoAdminPagina(BaseModel):
    itens: list[ProdutoAdminResumo]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
