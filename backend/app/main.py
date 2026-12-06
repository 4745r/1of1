from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.errors import registrar_handlers
from app.routers import admin_produtos, auth, catalogo, categorias, pedidos
from app.security import segredo_jwt


@asynccontextmanager
async def lifespan(_: FastAPI):
    segredo_jwt()  # falha logo na subida se o JWT_SECRET faltar ou for fraco
    yield


app = FastAPI(
    title="1/1 — API",
    version="0.1.0",
    description=(
        "API da loja de revenda **1/1**. Autenticação por JWT (`Authorization: Bearer <token>`). "
        "Erros seguem sempre o formato `{erro: {codigo, mensagem, detalhes}}`."
    ),
    lifespan=lifespan,
)

# CORS só para a origem do front-end.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

registrar_handlers(app)
app.include_router(auth.router)
app.include_router(catalogo.router)
app.include_router(pedidos.router)
app.include_router(categorias.router)
app.include_router(admin_produtos.router)


@app.get("/saude", tags=["Infra"], summary="Verifica se a API está no ar")
def saude():
    return {"status": "ok"}
