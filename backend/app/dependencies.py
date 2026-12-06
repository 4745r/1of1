from typing import Annotated, Iterator

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.errors import NaoAutenticado, Proibido
from app.models import Usuario
from app.repositories import usuario_repo
from app.security import ler_token

esquema_bearer = HTTPBearer(
    auto_error=False,
    description="Cole o token devolvido por POST /auth/login.",
)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db


Db = Annotated[Session, Depends(get_db)]


def usuario_atual(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(esquema_bearer)],
    db: Db,
) -> Usuario:
    if credenciais is None:
        raise NaoAutenticado(
            "Token de acesso ausente.",
            [{"campo": "Authorization", "regra": "cabeçalho obrigatório",
              "como_corrigir": "envie 'Authorization: Bearer <token>' (token de POST /auth/login)"}],
        )
    try:
        usuario_id = ler_token(credenciais.credentials)
    except jwt.ExpiredSignatureError:
        raise NaoAutenticado("Token expirado. Faça login novamente.")
    except (jwt.PyJWTError, ValueError):
        raise NaoAutenticado("Token inválido.")
    usuario = usuario_repo.por_id(db, usuario_id)
    if usuario is None:
        raise NaoAutenticado("Token inválido.")
    return usuario


UsuarioAtual = Annotated[Usuario, Depends(usuario_atual)]


def requer_admin(usuario: UsuarioAtual) -> Usuario:
    if usuario.papel != "admin":
        raise Proibido(
            "Esta ação é restrita a administradores.",
            [{"campo": "papel", "regra": "exige papel 'admin'",
              "como_corrigir": "entre com uma conta de administrador"}],
        )
    return usuario


Admin = Annotated[Usuario, Depends(requer_admin)]
