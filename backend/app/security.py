"""Hash de senha (bcrypt) e tokens JWT."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import settings

# Hash "de mentira" usado quando o e-mail não existe: o login gasta o mesmo
# tempo nos dois casos e não revela quais e-mails têm conta.
_HASH_FALSO = bcrypt.hashpw(b"senha-que-nunca-sera-usada", bcrypt.gensalt()).decode()


def gerar_hash(senha: str) -> str:
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


def verificar_senha(senha: str, senha_hash: str | None) -> bool:
    alvo = senha_hash or _HASH_FALSO
    try:
        confere = bcrypt.checkpw(senha.encode(), alvo.encode())
    except ValueError:
        return False
    return confere and senha_hash is not None


def segredo_jwt() -> str:
    segredo = settings.jwt_secret
    if not segredo or len(segredo) < 32:
        raise RuntimeError(
            "Defina JWT_SECRET no .env com pelo menos 32 caracteres "
            "(ex.: python -c \"import secrets; print(secrets.token_urlsafe(48))\")."
        )
    return segredo


def criar_token(usuario_id: int) -> tuple[str, int]:
    """Devolve (token, segundos até expirar)."""
    agora = datetime.now(timezone.utc)
    expira = timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(usuario_id), "iat": agora, "exp": agora + expira}
    token = jwt.encode(payload, segredo_jwt(), algorithm=settings.jwt_algorithm)
    return token, int(expira.total_seconds())


def ler_token(token: str) -> int:
    """Devolve o id do usuário ou levanta jwt.PyJWTError."""
    dados = jwt.decode(
        token,
        segredo_jwt(),
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "sub"]},
    )
    return int(dados["sub"])
