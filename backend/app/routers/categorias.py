"""CRUD de estilos e de tipos de peça (RF03). Leitura pública fica em routers/catalogo.py."""
from typing import Annotated

from fastapi import APIRouter, Path, Response

from app.dependencies import Admin, Db
from app.models import Estilo, TipoPeca
from app.schemas.admin import CategoriaAdminSaida, CategoriaAtualizar, CategoriaEntrada
from app.services import categoria_service

_401_403 = {401: {"description": "Token ausente, inválido ou expirado"},
            403: {"description": "Exige conta de administrador"}}

router = APIRouter(tags=["Admin — Categorias"])


def _crud(caminho: str, modelo, singular: str) -> None:
    """Registra listar (admin), criar, editar e desativar para um tipo de categoria."""
    rotulo = singular

    @router.get(f"/admin/{caminho}", response_model=list[CategoriaAdminSaida],
                summary=f"[Admin] Listar {singular}s, inclusive os desativados", responses=_401_403,
                name=f"admin_listar_{caminho}")
    def listar(db: Db, _: Admin):
        return categoria_service.listar(db, modelo, incluir_inativos=True)

    @router.post(f"/{caminho}", response_model=CategoriaAdminSaida, status_code=201,
                 summary=f"[Admin] Criar {singular}", name=f"criar_{caminho}",
                 responses={**_401_403, 409: {"description": "Nome já existe"},
                            422: {"description": "Dados inválidos"}})
    def criar(dados: CategoriaEntrada, db: Db, _: Admin):
        return categoria_service.criar(db, modelo, rotulo, dados)

    @router.put(f"/{caminho}/{{categoria_id}}", response_model=CategoriaAdminSaida,
                summary=f"[Admin] Editar {singular} (nome e ativo)", name=f"editar_{caminho}",
                responses={**_401_403, 404: {"description": "Não existe"},
                           409: {"description": "Nome já existe"}})
    def editar(categoria_id: Annotated[int, Path(ge=1)], dados: CategoriaAtualizar, db: Db, _: Admin):
        return categoria_service.atualizar(db, modelo, rotulo, categoria_id, dados)

    @router.delete(f"/{caminho}/{{categoria_id}}", status_code=204,
                   summary=f"[Admin] Desativar {singular} (não apaga de verdade)", name=f"desativar_{caminho}",
                   responses={**_401_403, 404: {"description": "Não existe"}})
    def desativar(categoria_id: Annotated[int, Path(ge=1)], db: Db, _: Admin):
        categoria_service.desativar(db, modelo, rotulo, categoria_id)
        return Response(status_code=204)


_crud("estilos", Estilo, "estilo")
_crud("tipos-peca", TipoPeca, "tipo de peça")
