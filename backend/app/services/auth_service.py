"""Regras de negócio de autenticação."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflito, DadosInvalidos, NaoAutenticado
from app.models import Usuario
from app.repositories import usuario_repo
from app.schemas.auth import LoginEntrada, PerfilAtualizar, RegistroEntrada, SenhaAlterar, TokenSaida
from app.security import criar_token, gerar_hash, verificar_senha


def _normalizar_email(email: str) -> str:
    return email.strip().lower()


def _email_ja_cadastrado() -> Conflito:
    return Conflito(
        "Já existe uma conta com este e-mail.",
        [{"campo": "email", "regra": "e-mail já cadastrado",
          "como_corrigir": "use outro e-mail ou faça login"}],
    )


def registrar(db: Session, dados: RegistroEntrada) -> Usuario:
    email = _normalizar_email(dados.email)
    if usuario_repo.por_email(db, email):
        raise _email_ja_cadastrado()
    try:
        # Quem se registra é sempre cliente: o papel nunca vem do corpo da requisição.
        usuario = usuario_repo.criar(
            db, nome=dados.nome, email=email, senha_hash=gerar_hash(dados.senha), papel="cliente"
        )
        db.commit()
    except IntegrityError:
        # Dois registros simultâneos com o mesmo e-mail: o UNIQUE do banco decide.
        db.rollback()
        raise _email_ja_cadastrado()
    return usuario


def autenticar(db: Session, dados: LoginEntrada) -> TokenSaida:
    usuario = usuario_repo.por_email(db, _normalizar_email(dados.email))
    # Mesma mensagem e mesmo custo de CPU para "e-mail não existe" e "senha errada".
    if not verificar_senha(dados.senha, usuario.senha_hash if usuario else None):
        raise NaoAutenticado("E-mail ou senha incorretos.")
    token, expira = criar_token(usuario.id)
    return TokenSaida(access_token=token, expira_em_segundos=expira)


def atualizar_perfil(db: Session, usuario: Usuario, dados: PerfilAtualizar) -> Usuario:
    email = _normalizar_email(dados.email)
    outro = usuario_repo.por_email(db, email)
    if outro is not None and outro.id != usuario.id:
        raise _email_ja_cadastrado()
    usuario.nome = dados.nome
    usuario.email = email
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _email_ja_cadastrado()
    return usuario


def alterar_senha(db: Session, usuario: Usuario, dados: SenhaAlterar) -> None:
    if not verificar_senha(dados.senha_atual, usuario.senha_hash):
        raise DadosInvalidos(
            "A senha atual está incorreta.",
            [{"campo": "senha_atual", "regra": "não confere",
              "como_corrigir": "digite a senha que você usa hoje para entrar"}],
        )
    usuario.senha_hash = gerar_hash(dados.nova_senha)
    db.commit()
