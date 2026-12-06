from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.dependencies import Admin, Db, UsuarioAtual
from app.schemas.pedido import (
    PedidoAdminSaida,
    PedidoEntrada,
    PedidoPagina,
    PedidoSaida,
    StatusEntrada,
    StatusPedido,
)
from app.services import pedido_service

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

_401 = {"description": "Token ausente, inválido ou expirado"}


@router.post(
    "",
    response_model=PedidoSaida,
    status_code=201,
    summary="Fechar pedido a partir da sacola",
    description=(
        "Cria o pedido e os itens e baixa o estoque em **uma única transação**. "
        "Preço e total são calculados no servidor; qualquer valor enviado pelo cliente é ignorado. "
        "Se uma peça não tiver estoque suficiente (por exemplo, uma peça única vendida antes), "
        "**nada é gravado** e a resposta é 409 listando cada peça problemática."
    ),
    responses={
        401: _401,
        409: {"description": "Estoque insuficiente ou peça esgotada; nada foi gravado"},
        422: {"description": "Sacola inválida (vazia, item repetido, opção inexistente, quantidade < 1)"},
    },
)
def fechar(dados: PedidoEntrada, db: Db, usuario: UsuarioAtual):
    return pedido_service.para_saida(pedido_service.fechar_pedido(db, usuario, dados))


@router.get(
    "/meus",
    response_model=list[PedidoSaida],
    summary="Histórico de pedidos do próprio cliente",
    responses={401: _401},
)
def meus(db: Db, usuario: UsuarioAtual):
    return [pedido_service.para_saida(p) for p in pedido_service.pedidos_do_usuario(db, usuario)]


@router.get(
    "",
    response_model=PedidoPagina,
    summary="[Admin] Listar todos os pedidos",
    responses={401: _401, 403: {"description": "Exige conta de administrador"}},
)
def listar_todos(
    db: Db,
    _: Admin,
    status: Annotated[StatusPedido | None, Query(description="Filtrar por status")] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return pedido_service.listar_todos(db, status=status, pagina=pagina, tamanho_pagina=tamanho_pagina)


@router.get(
    "/{pedido_id}",
    response_model=PedidoSaida,
    summary="Detalhe de um pedido (do próprio cliente; o admin vê qualquer um)",
    responses={401: _401, 404: {"description": "Não existe ou pertence a outra pessoa"}},
)
def detalhe(pedido_id: Annotated[int, Path(ge=1)], db: Db, usuario: UsuarioAtual):
    return pedido_service.para_saida(pedido_service.detalhar(db, usuario, pedido_id))


@router.patch(
    "/{pedido_id}/status",
    response_model=PedidoAdminSaida,
    summary="[Admin] Alterar o status do pedido",
    description=(
        "Transições: `aguardando_pagamento → pago → enviado → entregue`; "
        "`aguardando_pagamento` e `pago` também podem ir para `cancelado`. "
        "Cancelar devolve as peças ao estoque."
    ),
    responses={
        401: _401,
        403: {"description": "Exige conta de administrador"},
        404: {"description": "Pedido inexistente"},
        409: {"description": "Transição de status não permitida"},
    },
)
def alterar_status(pedido_id: Annotated[int, Path(ge=1)], dados: StatusEntrada, db: Db, _: Admin):
    return pedido_service.para_admin(pedido_service.alterar_status(db, pedido_id, dados.status))
