"""Acesso a dados do catálogo (consultas parametrizadas via ORM)."""
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import case, exists, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Estilo, Opcao, Produto, TipoPeca, produto_estilo


@dataclass
class LinhaCatalogo:
    produto: Produto
    estoque_total: int
    preco_a_partir: Decimal


def _agregado_das_opcoes():
    return (
        select(
            Opcao.produto_id.label("produto_id"),
            func.coalesce(func.sum(Opcao.estoque), 0).label("estoque_total"),
            func.min(Opcao.preco).label("preco_min"),
            func.min(case((Opcao.estoque > 0, Opcao.preco))).label("preco_min_disp"),
        )
        .group_by(Opcao.produto_id)
        .subquery()
    )


def _escapar_like(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def listar(
    db: Session,
    *,
    busca: str | None,
    tipo_peca_id: int | None,
    estilo_id: int | None,
    condicao: str | None,
    tamanho: str | None,
    ordem: str,
    pagina: int,
    tamanho_pagina: int,
) -> tuple[list[LinhaCatalogo], int]:
    agg = _agregado_das_opcoes()
    preco_ref = func.coalesce(agg.c.preco_min_disp, agg.c.preco_min)

    # Só entram no catálogo produtos ativos e com ao menos uma opção.
    filtros = [Produto.ativo.is_(True)]
    if busca:
        filtros.append(Produto.nome.ilike(f"%{_escapar_like(busca)}%", escape="\\"))
    if tipo_peca_id is not None:
        filtros.append(Produto.tipo_peca_id == tipo_peca_id)
    if estilo_id is not None:
        filtros.append(
            exists().where(
                produto_estilo.c.produto_id == Produto.id,
                produto_estilo.c.estilo_id == estilo_id,
            )
        )
    if condicao or tamanho:
        # Condição e tamanho valem para a MESMA opção, e só opções em estoque.
        cond_opcao = [Opcao.produto_id == Produto.id, Opcao.estoque > 0]
        if condicao:
            cond_opcao.append(Opcao.condicao == condicao)
        if tamanho:
            cond_opcao.append(Opcao.tamanho == tamanho)
        filtros.append(exists().where(*cond_opcao))

    base = select(Produto.id).join(agg, agg.c.produto_id == Produto.id).where(*filtros)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    # Esgotados sempre por último; depois, a ordenação escolhida.
    esgotado_por_ultimo = (agg.c.estoque_total == 0).asc()
    if ordem == "menor_preco":
        desempate = [preco_ref.asc(), Produto.id.asc()]
    elif ordem == "maior_preco":
        desempate = [preco_ref.desc(), Produto.id.asc()]
    else:  # recentes
        desempate = [Produto.criado_em.desc(), Produto.id.desc()]

    consulta = (
        select(Produto, agg.c.estoque_total, preco_ref.label("preco_a_partir"))
        .join(agg, agg.c.produto_id == Produto.id)
        .where(*filtros)
        .options(joinedload(Produto.tipo_peca), selectinload(Produto.estilos))
        .order_by(esgotado_por_ultimo, *desempate)
        .limit(tamanho_pagina)
        .offset((pagina - 1) * tamanho_pagina)
    )
    linhas = [LinhaCatalogo(p, int(est), preco) for p, est, preco in db.execute(consulta).unique()]
    return linhas, total


def tamanhos_em_estoque(db: Session, produto_ids: list[int]) -> dict[int, set[str]]:
    if not produto_ids:
        return {}
    consulta = select(Opcao.produto_id, Opcao.tamanho).where(
        Opcao.produto_id.in_(produto_ids), Opcao.estoque > 0
    )
    resultado: dict[int, set[str]] = {i: set() for i in produto_ids}
    for produto_id, tamanho in db.execute(consulta):
        resultado[produto_id].add(tamanho)
    return resultado


def obter_ativo(db: Session, produto_id: int) -> Produto | None:
    consulta = (
        select(Produto)
        .where(Produto.id == produto_id, Produto.ativo.is_(True))
        .options(
            joinedload(Produto.tipo_peca),
            selectinload(Produto.estilos),
            selectinload(Produto.opcoes),
        )
    )
    return db.execute(consulta).unique().scalar_one_or_none()


def listar_estilos_ativos(db: Session) -> list[Estilo]:
    return list(db.scalars(select(Estilo).where(Estilo.ativo.is_(True)).order_by(Estilo.nome)))


def listar_tipos_ativos(db: Session) -> list[TipoPeca]:
    return list(db.scalars(select(TipoPeca).where(TipoPeca.ativo.is_(True)).order_by(TipoPeca.nome)))


# ------------------------------------------------------------------ admin
def obter_para_admin(db: Session, produto_id: int) -> Produto | None:
    """Produto ativo OU desativado, com todas as opções."""
    consulta = (
        select(Produto)
        .where(Produto.id == produto_id)
        .options(
            joinedload(Produto.tipo_peca),
            selectinload(Produto.estilos),
            selectinload(Produto.opcoes),
        )
        # Relê do banco mesmo que o objeto já esteja na sessão: depois de um commit
        # (expire_on_commit=False) os relacionamentos carregados antes ficariam velhos.
        .execution_options(populate_existing=True)
    )
    return db.execute(consulta).unique().scalar_one_or_none()


def listar_para_admin(
    db: Session,
    *,
    busca: str | None,
    ativo: bool | None,
    tipo_peca_id: int | None,
    pagina: int,
    tamanho_pagina: int,
) -> tuple[list[tuple[Produto, int, int]], int]:
    """Todos os produtos (inclusive desativados e sem opções) para a tabela do admin."""
    agg = (
        select(
            Opcao.produto_id.label("produto_id"),
            func.coalesce(func.sum(Opcao.estoque), 0).label("estoque_total"),
            func.count(Opcao.id).label("n_opcoes"),
        )
        .group_by(Opcao.produto_id)
        .subquery()
    )
    filtros = []
    if busca:
        filtros.append(Produto.nome.ilike(f"%{_escapar_like(busca)}%", escape="\\"))
    if ativo is not None:
        filtros.append(Produto.ativo.is_(ativo))
    if tipo_peca_id is not None:
        filtros.append(Produto.tipo_peca_id == tipo_peca_id)

    total = db.scalar(select(func.count()).select_from(Produto).where(*filtros)) or 0
    consulta = (
        select(
            Produto,
            func.coalesce(agg.c.estoque_total, 0),
            func.coalesce(agg.c.n_opcoes, 0),
        )
        .outerjoin(agg, agg.c.produto_id == Produto.id)
        .where(*filtros)
        .options(joinedload(Produto.tipo_peca), selectinload(Produto.estilos))
        .order_by(Produto.criado_em.desc(), Produto.id.desc())
        .limit(tamanho_pagina)
        .offset((pagina - 1) * tamanho_pagina)
    )
    linhas = [(p, int(est), int(n)) for p, est, n in db.execute(consulta).unique()]
    return linhas, total
