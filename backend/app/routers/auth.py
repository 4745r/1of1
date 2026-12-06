from fastapi import APIRouter, Response

from app.dependencies import Db, UsuarioAtual
from app.schemas.auth import (
    LoginEntrada,
    PerfilAtualizar,
    RegistroEntrada,
    SenhaAlterar,
    TokenSaida,
    UsuarioSaida,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Autenticação"])

_ERRO = {"description": "Erro no formato padrão {erro: {codigo, mensagem, detalhes}}"}


@router.post(
    "/registro",
    response_model=UsuarioSaida,
    status_code=201,
    summary="Criar conta de cliente",
    responses={409: {**_ERRO, "description": "E-mail já cadastrado"},
               422: {**_ERRO, "description": "Dados inválidos"}},
)
def registro(dados: RegistroEntrada, db: Db):
    return auth_service.registrar(db, dados)


@router.post(
    "/login",
    response_model=TokenSaida,
    summary="Entrar e receber o JWT",
    responses={401: {**_ERRO, "description": "E-mail ou senha incorretos"}},
)
def login(dados: LoginEntrada, db: Db):
    return auth_service.autenticar(db, dados)


@router.get(
    "/eu",
    response_model=UsuarioSaida,
    summary="Dados do usuário logado",
    responses={401: {**_ERRO, "description": "Token ausente, inválido ou expirado"}},
)
def eu(usuario: UsuarioAtual):
    return usuario


@router.patch(
    "/eu",
    response_model=UsuarioSaida,
    summary="Editar o próprio perfil (nome e e-mail)",
    responses={401: {"description": "Token ausente, inválido ou expirado"},
               409: {"description": "E-mail já usado por outra conta"},
               422: {"description": "Dados inválidos"}},
)
def editar_perfil(dados: PerfilAtualizar, db: Db, usuario: UsuarioAtual):
    return auth_service.atualizar_perfil(db, usuario, dados)


@router.post(
    "/eu/senha",
    status_code=204,
    summary="Alterar a própria senha",
    description="Exige a senha atual. Os tokens já emitidos continuam válidos até expirar.",
    responses={401: {"description": "Token ausente, inválido ou expirado"},
               422: {"description": "Senha atual incorreta ou nova senha inválida"}},
)
def alterar_senha(dados: SenhaAlterar, db: Db, usuario: UsuarioAtual):
    auth_service.alterar_senha(db, usuario, dados)
    return Response(status_code=204)
