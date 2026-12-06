from typing import TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Estilo, TipoPeca

Categoria = TypeVar("Categoria", Estilo, TipoPeca)


def listar(db: Session, modelo: type[Categoria], *, incluir_inativos: bool) -> list[Categoria]:
    consulta = select(modelo).order_by(modelo.nome)
    if not incluir_inativos:
        consulta = consulta.where(modelo.ativo.is_(True))
    return list(db.scalars(consulta))


def obter(db: Session, modelo: type[Categoria], categoria_id: int) -> Categoria | None:
    return db.get(modelo, categoria_id)


def por_nome(db: Session, modelo: type[Categoria], nome: str) -> Categoria | None:
    """Busca sem diferenciar maiúsculas: 'Streetwear' e 'streetwear' são o mesmo nome."""
    return db.scalar(select(modelo).where(func.lower(modelo.nome) == nome.lower()))
