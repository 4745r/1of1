"""CRUD de produtos e opções (RF04) e controle de estoque.

Regras:
- exclusão de produto é SEMPRE desativação (soft delete): produto com pedido não pode sumir;
- opção já vendida não é apagada (o banco também bloqueia, FK RESTRICT);
- tamanho e condição identificam a opção e não mudam; só preço e estoque.
"""
import math

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflito, DadosInvalidos, NaoEncontrado
from app.models import Estilo, ItemPedido, Opcao, Produto, TipoPeca
from app.repositories import produto_repo
from app.schemas.admin import (
    CategoriaAdminSaida,
    OpcaoAtualizar,
    OpcaoEntrada,
    ProdutoAdminPagina,
    ProdutoAdminResumo,
    ProdutoAdminSaida,
    ProdutoAtualizar,
    ProdutoEntrada,
)
from app.schemas.catalogo import OpcaoSaida
from app.services.catalogo_service import _chave_tamanho


def _produto_ou_404(db: Session, produto_id: int) -> Produto:
    produto = produto_repo.obter_para_admin(db, produto_id)
    if produto is None:
        raise NaoEncontrado("Produto não encontrado.", [{"campo": "produto_id", "regra": "não existe"}])
    return produto


def _opcao_ou_404(db: Session, opcao_id: int, *, travar: bool = False) -> Opcao:
    consulta = select(Opcao).where(Opcao.id == opcao_id)
    if travar:
        consulta = consulta.with_for_update()
    opcao = db.scalars(consulta).first()
    if opcao is None:
        raise NaoEncontrado("Opção não encontrada.", [{"campo": "opcao_id", "regra": "não existe"}])
    return opcao


def _validar_referencias(
    db: Session, tipo_peca_id: int, estilo_ids: list[int], atual: Produto | None = None
) -> tuple[TipoPeca, list[Estilo]]:
    problemas = []
    tipo = db.get(TipoPeca, tipo_peca_id)
    if tipo is None:
        problemas.append({"campo": "tipo_peca_id", "regra": "tipo de peça inexistente",
                          "como_corrigir": "use um id de GET /admin/tipos-peca"})
    elif not tipo.ativo and not (atual and atual.tipo_peca_id == tipo.id):
        problemas.append({"campo": "tipo_peca_id", "regra": "tipo de peça desativado",
                          "como_corrigir": "escolha um tipo ativo ou reative este"})

    estilos: list[Estilo] = []
    ja_no_produto = {e.id for e in atual.estilos} if atual else set()
    for estilo_id in estilo_ids:
        estilo = db.get(Estilo, estilo_id)
        if estilo is None:
            problemas.append({"campo": "estilo_ids", "estilo_id": estilo_id, "regra": "estilo inexistente",
                              "como_corrigir": "use ids de GET /admin/estilos"})
        elif not estilo.ativo and estilo.id not in ja_no_produto:
            problemas.append({"campo": "estilo_ids", "estilo_id": estilo_id, "regra": "estilo desativado",
                              "como_corrigir": "escolha um estilo ativo ou reative este"})
        else:
            estilos.append(estilo)
    if problemas:
        raise DadosInvalidos("Há referências inválidas no produto.", problemas)
    return tipo, estilos


def _conflito_opcao_repetida(opcao: OpcaoEntrada) -> Conflito:
    return Conflito(
        f"O produto já tem a opção {opcao.tamanho} / {opcao.condicao}.",
        [{"campo": "tamanho/condicao", "regra": "uma opção por tamanho e condição",
          "como_corrigir": "edite a opção existente (PUT /opcoes/{id})"}],
    )


# ------------------------------------------------------------------ produtos
def criar_produto(db: Session, dados: ProdutoEntrada) -> ProdutoAdminSaida:
    tipo, estilos = _validar_referencias(db, dados.tipo_peca_id, dados.estilo_ids)
    produto = Produto(
        nome=dados.nome, marca=dados.marca, descricao=dados.descricao,
        imagem_url=dados.imagem_url, tipo_peca_id=tipo.id, estilos=estilos,
        opcoes=[Opcao(tamanho=o.tamanho, condicao=o.condicao, preco=o.preco, estoque=o.estoque)
                for o in dados.opcoes],
    )
    db.add(produto)
    db.commit()
    return para_saida(_produto_ou_404(db, produto.id))


def atualizar_produto(db: Session, produto_id: int, dados: ProdutoAtualizar) -> ProdutoAdminSaida:
    produto = _produto_ou_404(db, produto_id)
    tipo, estilos = _validar_referencias(db, dados.tipo_peca_id, dados.estilo_ids, atual=produto)
    produto.nome, produto.marca, produto.descricao = dados.nome, dados.marca, dados.descricao
    produto.imagem_url, produto.ativo = dados.imagem_url, dados.ativo
    produto.tipo_peca_id = tipo.id
    produto.estilos = estilos
    db.commit()
    return para_saida(_produto_ou_404(db, produto_id))


def desativar_produto(db: Session, produto_id: int) -> None:
    produto = _produto_ou_404(db, produto_id)
    produto.ativo = False  # nunca apaga de verdade; idempotente
    db.commit()


def obter_produto(db: Session, produto_id: int) -> ProdutoAdminSaida:
    return para_saida(_produto_ou_404(db, produto_id))


def listar_produtos(
    db: Session, *, busca: str | None, ativo: bool | None, tipo_peca_id: int | None,
    pagina: int, tamanho_pagina: int,
) -> ProdutoAdminPagina:
    busca = busca.strip() if busca else None
    linhas, total = produto_repo.listar_para_admin(
        db, busca=busca or None, ativo=ativo, tipo_peca_id=tipo_peca_id,
        pagina=pagina, tamanho_pagina=tamanho_pagina,
    )
    return ProdutoAdminPagina(
        itens=[
            ProdutoAdminResumo(
                id=p.id, nome=p.nome, marca=p.marca, imagem_url=p.imagem_url, ativo=p.ativo,
                tipo_peca=CategoriaAdminSaida.model_validate(p.tipo_peca),
                estilos=[CategoriaAdminSaida.model_validate(e) for e in sorted(p.estilos, key=lambda e: e.nome)],
                n_opcoes=n, estoque_total=est,
            )
            for p, est, n in linhas
        ],
        total=total, pagina=pagina, tamanho_pagina=tamanho_pagina,
        paginas=math.ceil(total / tamanho_pagina) if total else 0,
    )


# -------------------------------------------------------------------- opções
def adicionar_opcao(db: Session, produto_id: int, dados: OpcaoEntrada) -> OpcaoSaida:
    produto = _produto_ou_404(db, produto_id)
    if any(o.tamanho == dados.tamanho and o.condicao == dados.condicao for o in produto.opcoes):
        raise _conflito_opcao_repetida(dados)
    opcao = Opcao(produto_id=produto.id, tamanho=dados.tamanho, condicao=dados.condicao,
                  preco=dados.preco, estoque=dados.estoque)
    try:
        db.add(opcao)
        db.commit()
    except IntegrityError:  # corrida: o UNIQUE do banco decide
        db.rollback()
        raise _conflito_opcao_repetida(dados)
    return OpcaoSaida.model_validate(opcao)


def atualizar_opcao(db: Session, opcao_id: int, dados: OpcaoAtualizar) -> OpcaoSaida:
    # Trava a linha: o ajuste de estoque não se mistura com uma compra em andamento.
    opcao = _opcao_ou_404(db, opcao_id, travar=True)
    opcao.preco, opcao.estoque = dados.preco, dados.estoque
    db.commit()
    return OpcaoSaida.model_validate(opcao)


def remover_opcao(db: Session, opcao_id: int) -> None:
    opcao = _opcao_ou_404(db, opcao_id, travar=True)
    if db.scalar(select(exists().where(ItemPedido.opcao_id == opcao_id))):
        db.rollback()
        raise Conflito(
            "Esta opção já foi vendida e não pode ser apagada.",
            [{"campo": "opcao_id", "regra": "opção com pedidos é parte do histórico",
              "como_corrigir": "zere o estoque (PUT /opcoes/{id}) ou desative o produto"}],
        )
    try:
        db.delete(opcao)
        db.commit()
    except IntegrityError:  # alguém comprou entre a checagem e o delete
        db.rollback()
        raise Conflito("Esta opção acabou de ser vendida e não pode ser apagada.")


# ------------------------------------------------------------------- saída
def para_saida(produto: Produto) -> ProdutoAdminSaida:
    opcoes = sorted(produto.opcoes, key=lambda o: (_chave_tamanho(o.tamanho), o.condicao))
    return ProdutoAdminSaida(
        id=produto.id, nome=produto.nome, marca=produto.marca, descricao=produto.descricao,
        imagem_url=produto.imagem_url, ativo=produto.ativo,
        tipo_peca=CategoriaAdminSaida.model_validate(produto.tipo_peca),
        estilos=[CategoriaAdminSaida.model_validate(e) for e in sorted(produto.estilos, key=lambda e: e.nome)],
        opcoes=[OpcaoSaida.model_validate(o) for o in opcoes],
        estoque_total=sum(o.estoque for o in opcoes),
        criado_em=produto.criado_em,
    )
