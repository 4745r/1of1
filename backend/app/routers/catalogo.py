from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query

from app.dependencies import Db
from app.repositories import produto_repo
from app.schemas.catalogo import EstiloSaida, ProdutoDetalhe, ProdutoPagina, TipoPecaSaida
from app.services import catalogo_service

router = APIRouter(tags=["Catálogo"])


@router.get("/estilos", response_model=list[EstiloSaida], summary="Listar estilos ativos")
def estilos(db: Db):
    return produto_repo.listar_estilos_ativos(db)


@router.get("/tipos-peca", response_model=list[TipoPecaSaida], summary="Listar tipos de peça ativos")
def tipos_peca(db: Db):
    return produto_repo.listar_tipos_ativos(db)


@router.get(
    "/produtos",
    response_model=ProdutoPagina,
    summary="Catálogo paginado, com busca e filtros",
    description=(
        "Lista só produtos **ativos**. Peças esgotadas continuam na lista, mas sempre no final. "
        "Os filtros de `condicao` e `tamanho` consideram apenas opções com estoque. "
        "Valores em dinheiro vêm como texto decimal (ex.: `\"1250.00\"`) para não perder precisão."
    ),
)
def produtos(
    db: Db,
    busca: Annotated[str | None, Query(max_length=100, description="Parte do nome da peça")] = None,
    tipo: Annotated[int | None, Query(ge=1, description="Id do tipo de peça")] = None,
    estilo: Annotated[int | None, Query(ge=1, description="Id do estilo")] = None,
    condicao: Annotated[Literal["novo", "usado"] | None, Query(description="Condição")] = None,
    tamanho: Annotated[str | None, Query(max_length=10, description="Ex.: M, 42, ÚNICO")] = None,
    ordem: Annotated[
        Literal["recentes", "menor_preco", "maior_preco"], Query(description="Ordenação")
    ] = "recentes",
    pagina: Annotated[int, Query(ge=1, description="Página, começando em 1")] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=48, description="Itens por página")] = 12,
):
    return catalogo_service.listar_catalogo(
        db,
        busca=busca,
        tipo_peca_id=tipo,
        estilo_id=estilo,
        condicao=condicao,
        tamanho=tamanho,
        ordem=ordem,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )


@router.get(
    "/produtos/{produto_id}",
    response_model=ProdutoDetalhe,
    summary="Detalhe do produto, com todas as opções",
    responses={404: {"description": "Produto inexistente ou desativado"}},
)
def produto_detalhe(produto_id: Annotated[int, Path(ge=1)], db: Db):
    return catalogo_service.detalhar(db, produto_id)
