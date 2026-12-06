"""CRUD de categorias (estilos e tipos de peça). Exclusão é sempre desativação."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflito, NaoEncontrado
from app.repositories import categoria_repo
from app.schemas.admin import CategoriaAtualizar, CategoriaEntrada


def _nome_repetido(rotulo: str) -> Conflito:
    return Conflito(
        f"Já existe um {rotulo} com este nome.",
        [{"campo": "nome", "regra": "nome único (sem diferenciar maiúsculas)",
          "como_corrigir": "escolha outro nome ou edite o existente"}],
    )


def _obter(db: Session, modelo, rotulo: str, categoria_id: int):
    obj = categoria_repo.obter(db, modelo, categoria_id)
    if obj is None:
        raise NaoEncontrado(f"{rotulo.capitalize()} não encontrado.", [{"campo": "id", "regra": "não existe"}])
    return obj


def listar(db: Session, modelo, *, incluir_inativos: bool):
    return categoria_repo.listar(db, modelo, incluir_inativos=incluir_inativos)


def criar(db: Session, modelo, rotulo: str, dados: CategoriaEntrada):
    if categoria_repo.por_nome(db, modelo, dados.nome):
        raise _nome_repetido(rotulo)
    obj = modelo(nome=dados.nome)
    try:
        db.add(obj)
        db.commit()
    except IntegrityError:  # corrida: o UNIQUE do banco decide
        db.rollback()
        raise _nome_repetido(rotulo)
    return obj


def atualizar(db: Session, modelo, rotulo: str, categoria_id: int, dados: CategoriaAtualizar):
    obj = _obter(db, modelo, rotulo, categoria_id)
    outro = categoria_repo.por_nome(db, modelo, dados.nome)
    if outro is not None and outro.id != obj.id:
        raise _nome_repetido(rotulo)
    obj.nome = dados.nome
    obj.ativo = dados.ativo
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _nome_repetido(rotulo)
    return obj


def desativar(db: Session, modelo, rotulo: str, categoria_id: int) -> None:
    obj = _obter(db, modelo, rotulo, categoria_id)
    obj.ativo = False  # idempotente: desativar de novo não dá erro
    db.commit()
