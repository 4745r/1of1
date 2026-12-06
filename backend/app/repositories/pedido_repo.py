"""Acesso a dados de pedidos."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import ItemPedido, Opcao, Pedido


def _com_itens():
    return (
        selectinload(Pedido.itens).selectinload(ItemPedido.opcao).selectinload(Opcao.produto),
        selectinload(Pedido.usuario),
    )


def opcoes_bloqueadas(db: Session, ids: list[int]) -> list[Opcao]:
    """Trava as linhas das opções (SELECT ... FOR UPDATE) em ordem de id.

    Dois pedidos disputando a mesma peça esperam um pelo outro; a ordem fixa
    por id evita deadlock entre pedidos que usam várias opções em comum.
    """
    consulta = (
        select(Opcao)
        .where(Opcao.id.in_(ids))
        .order_by(Opcao.id)
        .with_for_update()
        .options(selectinload(Opcao.produto))
    )
    return list(db.scalars(consulta))


def obter(db: Session, pedido_id: int) -> Pedido | None:
    consulta = (
        select(Pedido)
        .where(Pedido.id == pedido_id)
        .options(*_com_itens())
        .execution_options(populate_existing=True)  # relê do banco após commits na mesma sessão
    )
    return db.scalars(consulta).first()


def obter_bloqueado(db: Session, pedido_id: int) -> Pedido | None:
    return db.scalars(
        select(Pedido).where(Pedido.id == pedido_id).with_for_update().options(*_com_itens())
    ).first()


def listar_do_usuario(db: Session, usuario_id: int) -> list[Pedido]:
    consulta = (
        select(Pedido)
        .where(Pedido.usuario_id == usuario_id)
        .order_by(Pedido.criado_em.desc(), Pedido.id.desc())
        .options(*_com_itens())
    )
    return list(db.scalars(consulta))


def listar_todos(
    db: Session, *, status: str | None, pagina: int, tamanho_pagina: int
) -> tuple[list[Pedido], int]:
    filtros = [Pedido.status == status] if status else []
    total = db.scalar(select(func.count()).select_from(Pedido).where(*filtros)) or 0
    consulta = (
        select(Pedido)
        .where(*filtros)
        .order_by(Pedido.criado_em.desc(), Pedido.id.desc())
        .limit(tamanho_pagina)
        .offset((pagina - 1) * tamanho_pagina)
        .options(*_com_itens())
    )
    return list(db.scalars(consulta)), total
