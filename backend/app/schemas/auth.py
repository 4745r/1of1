from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegistroEntrada(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"nome": "Maria Souza", "email": "maria@exemplo.com", "senha": "uma-senha-forte-123"}]
        }
    )

    @field_validator("nome")
    @classmethod
    def _nome_sem_espacos_nas_pontas(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("o nome precisa ter pelo menos 2 caracteres")
        return v

    @field_validator("senha")
    @classmethod
    def _limite_do_bcrypt(cls, v: str) -> str:
        # bcrypt só considera os primeiros 72 bytes; acima disso é erro.
        if len(v.encode()) > 72:
            raise ValueError("a senha pode ter no máximo 72 bytes (evite muitos acentos ou emojis)")
        return v


class PerfilAtualizar(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"nome": "Maria Souza", "email": "maria@exemplo.com"}]}
    )

    @field_validator("nome")
    @classmethod
    def _nome(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("o nome precisa ter pelo menos 2 caracteres")
        return v


class SenhaAlterar(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=200)
    nova_senha: str = Field(min_length=8, max_length=72)

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"senha_atual": "uma-senha-forte-123", "nova_senha": "outra-senha-forte-456"}]}
    )

    @field_validator("nova_senha")
    @classmethod
    def _limite_do_bcrypt(cls, v: str) -> str:
        if len(v.encode()) > 72:
            raise ValueError("a senha pode ter no máximo 72 bytes (evite muitos acentos ou emojis)")
        return v


class LoginEntrada(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=200)

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"email": "maria@exemplo.com", "senha": "uma-senha-forte-123"}]}
    )


class UsuarioSaida(BaseModel):
    id: int
    nome: str
    email: EmailStr
    papel: str
    criado_em: datetime

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [{"id": 2, "nome": "Maria Souza", "email": "maria@exemplo.com",
                          "papel": "cliente", "criado_em": "2026-12-03T14:30:00Z"}]
        },
    )


class TokenSaida(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expira_em_segundos: int

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...", "token_type": "bearer",
                          "expira_em_segundos": 3600}]
        }
    )
