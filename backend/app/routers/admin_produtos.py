"""CRUD de produtos e opções, e controle de estoque (RF04). Tudo exige administrador."""
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.dependencies import Admin, Db
from app.schemas.admin import (
    OpcaoAtualizar,
    OpcaoEntrada,
    ProdutoAdminPagina,
    ProdutoAdminSaida,
    ProdutoAtualizar,
    ProdutoEntrada,
)
from app.schemas.catalogo import OpcaoSaida
from app.services import produto_admin_service as svc

router = APIRouter(tags=["Admin — Produtos"])

_401_403 = {401: {"description": "Token ausente, inválido ou expirado"},
            403: {"description": "Exige conta de administrador"}}
_404 = {404: {"description": "Não existe"}}


@router.get("/admin/produtos", response_model=ProdutoAdminPagina,
            summary="[Admin] Listar todos os produtos, inclusive desativados", responses=_401_403)
def listar(
    db: Db, _: Admin,
    busca: Annotated[str | None, Query(max_length=100, description="Parte do nome")] = None,
    ativo: Annotated[bool | None, Query(description="true = só ativos; false = só desativados")] = None,
    tipo: Annotated[int | None, Query(ge=1, description="Id do tipo de peça")] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return svc.listar_produtos(db, busca=busca, ativo=ativo, tipo_peca_id=tipo,
                               pagina=pagina, tamanho_pagina=tamanho_pagina)


@router.get("/admin/produtos/{produto_id}", response_model=ProdutoAdminSaida,
            summary="[Admin] Detalhe do produto (ativo ou não), com todas as opções",
            responses={**_401_403, **_404})
def detalhe(produto_id: Annotated[int, Path(ge=1)], db: Db, _: Admin):
    return svc.obter_produto(db, produto_id)


@router.post("/produtos", response_model=ProdutoAdminSaida, status_code=201,
             summary="[Admin] Criar produto com suas opções",
             description="Preço deve ser maior que zero e estoque maior ou igual a zero (validado aqui "
                         "e também por CHECK no banco). Peça única = opção com estoque 1.",
             responses={**_401_403, 422: {"description": "Dados inválidos"}})
def criar(dados: ProdutoEntrada, db: Db, _: Admin):
    return svc.criar_produto(db, dados)


@router.put("/produtos/{produto_id}", response_model=ProdutoAdminSaida,
            summary="[Admin] Editar produto (dados, tipo, estilos, ativo)",
            description="Não mexe nas opções: use `/produtos/{id}/opcoes` e `/opcoes/{id}`.",
            responses={**_401_403, **_404, 422: {"description": "Dados inválidos"}})
def editar(produto_id: Annotated[int, Path(ge=1)], dados: ProdutoAtualizar, db: Db, _: Admin):
    return svc.atualizar_produto(db, produto_id, dados)


@router.delete("/produtos/{produto_id}", status_code=204,
               summary="[Admin] Desativar produto (soft delete; nunca apaga de verdade)",
               description="O produto sai do catálogo, mas continua no banco e nos pedidos antigos. "
                           "Para reativar, use PUT com `ativo: true`.",
               responses={**_401_403, **_404})
def desativar(produto_id: Annotated[int, Path(ge=1)], db: Db, _: Admin):
    svc.desativar_produto(db, produto_id)
    return Response(status_code=204)


@router.post("/produtos/{produto_id}/opcoes", response_model=OpcaoSaida, status_code=201,
             summary="[Admin] Adicionar opção (tamanho + condição) ao produto",
             responses={**_401_403, **_404, 409: {"description": "Já existe esse tamanho nessa condição"},
                        422: {"description": "Dados inválidos"}})
def adicionar_opcao(produto_id: Annotated[int, Path(ge=1)], dados: OpcaoEntrada, db: Db, _: Admin):
    return svc.adicionar_opcao(db, produto_id, dados)


@router.put("/opcoes/{opcao_id}", response_model=OpcaoSaida,
            summary="[Admin] Ajustar preço e estoque da opção",
            description="Define o estoque como valor absoluto. Tamanho e condição não mudam: "
                        "se errou, apague a opção (se nunca foi vendida) e crie outra.",
            responses={**_401_403, **_404, 422: {"description": "Preço <= 0 ou estoque < 0"}})
def ajustar_opcao(opcao_id: Annotated[int, Path(ge=1)], dados: OpcaoAtualizar, db: Db, _: Admin):
    return svc.atualizar_opcao(db, opcao_id, dados)


@router.delete("/opcoes/{opcao_id}", status_code=204,
               summary="[Admin] Apagar opção que nunca foi vendida",
               responses={**_401_403, **_404, 409: {"description": "Opção já vendida"}})
def apagar_opcao(opcao_id: Annotated[int, Path(ge=1)], db: Db, _: Admin):
    svc.remover_opcao(db, opcao_id)
    return Response(status_code=204)
