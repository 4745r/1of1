"""Erros da aplicação e tratamento centralizado.

Toda resposta de erro tem o mesmo formato JSON:

    {"erro": {"codigo": "...", "mensagem": "...", "detalhes": [...]}}

Regras de negócio levantam ErroApp (ou uma subclasse); as rotas não montam
resposta de erro à mão.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("oneofone")


class ErroApp(Exception):
    status_code = 500
    codigo = "erro_interno"

    def __init__(self, mensagem: str, detalhes: list[dict] | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes or []
        self.headers: dict[str, str] = {}


class NaoAutenticado(ErroApp):
    """401: não sei quem você é (token ausente, inválido ou expirado)."""

    status_code = 401
    codigo = "nao_autenticado"

    def __init__(self, mensagem: str, detalhes: list[dict] | None = None):
        super().__init__(mensagem, detalhes)
        self.headers = {"WWW-Authenticate": "Bearer"}


class Proibido(ErroApp):
    """403: sei quem você é, mas você não pode fazer isso."""

    status_code = 403
    codigo = "proibido"


class NaoEncontrado(ErroApp):
    status_code = 404
    codigo = "nao_encontrado"


class DadosInvalidos(ErroApp):
    """422: a requisição é legível, mas viola uma regra (ex.: id que não existe)."""

    status_code = 422
    codigo = "validacao"


class Conflito(ErroApp):
    """409: o dado é válido, mas o estado atual do sistema recusa a operação."""

    status_code = 409
    codigo = "conflito"


def _resposta(status: int, codigo: str, mensagem: str, detalhes=None, headers=None):
    corpo = {"erro": {"codigo": codigo, "mensagem": mensagem, "detalhes": detalhes or []}}
    return JSONResponse(status_code=status, content=corpo, headers=headers)


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(ErroApp)
    async def _erro_app(_: Request, exc: ErroApp):
        return _resposta(exc.status_code, exc.codigo, exc.mensagem, exc.detalhes, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validacao(_: Request, exc: RequestValidationError):
        erros = exc.errors()
        # 400 = sintaxe (JSON ilegível); 422 = JSON legível que viola uma regra.
        if any(e.get("type") == "json_invalid" for e in erros):
            return _resposta(
                400, "json_invalido",
                "O corpo da requisição não é um JSON válido.",
                [{"campo": "corpo", "regra": "JSON malformado", "como_corrigir": "envie um JSON bem formado"}],
            )
        detalhes = [
            {
                "campo": ".".join(str(p) for p in e["loc"] if p != "body"),
                "regra": e["msg"],
            }
            for e in erros
        ]
        return _resposta(422, "validacao", "Os dados enviados são inválidos.", detalhes)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        codigos = {404: "nao_encontrado", 405: "metodo_nao_permitido"}
        return _resposta(
            exc.status_code,
            codigos.get(exc.status_code, "erro_http"),
            str(exc.detail),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def _inesperado(_: Request, exc: Exception):
        log.exception("Erro inesperado", exc_info=exc)
        return _resposta(500, "erro_interno", "Erro interno. Tente novamente mais tarde.")
