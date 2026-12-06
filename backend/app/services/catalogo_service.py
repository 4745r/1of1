"""Regras do catálogo público: o que significa 'esgotado' e 'última peça'."""
import math
import re
from decimal import Decimal

from sqlalchemy.orm import Session

from app.errors import NaoEncontrado
from app.models import Produto
from app.repositories import produto_repo
from app.schemas.catalogo import (
    OpcaoSaida,
    ProdutoDetalhe,
    ProdutoPagina,
    ProdutoResumo,
)

_ORDEM_LETRAS = {"PP": 0, "P": 1, "M": 2, "G": 3, "GG": 4, "XG": 5, "XGG": 6}


def _chave_tamanho(tamanho: str):
    """Letras na ordem de vestuário, números em ordem numérica, ÚNICO por último."""
    t = tamanho.strip().upper()
    if t in _ORDEM_LETRAS:
        return (0, _ORDEM_LETRAS[t], t)
    if re.fullmatch(r"\d+([.,]\d+)?", t):
        return (1, float(t.replace(",", ".")), t)
    return (2, 0, t)


def _resumo(produto: Produto, estoque_total: int, preco: Decimal, tamanhos: set[str]) -> dict:
    return {
        "id": produto.id,
        "nome": produto.nome,
        "marca": produto.marca,
        "imagem_url": produto.imagem_url,
        "tipo_peca": produto.tipo_peca,
        "estilos": sorted(produto.estilos, key=lambda e: e.nome),
        "preco_a_partir": preco,
        "tamanhos_disponiveis": sorted(tamanhos, key=_chave_tamanho),
        "esgotado": estoque_total == 0,
        # Última peça do card: só resta 1 unidade somando todas as opções.
        "ultima_peca": estoque_total == 1,
    }


def listar_catalogo(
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
) -> ProdutoPagina:
    busca = busca.strip() if busca else None
    linhas, total = produto_repo.listar(
        db,
        busca=busca or None,
        tipo_peca_id=tipo_peca_id,
        estilo_id=estilo_id,
        condicao=condicao,
        tamanho=tamanho.strip() if tamanho else None,
        ordem=ordem,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )
    tamanhos = produto_repo.tamanhos_em_estoque(db, [l.produto.id for l in linhas])
    itens = [
        ProdutoResumo(**_resumo(l.produto, l.estoque_total, l.preco_a_partir, tamanhos[l.produto.id]))
        for l in linhas
    ]
    return ProdutoPagina(
        itens=itens,
        total=total,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
        paginas=math.ceil(total / tamanho_pagina) if total else 0,
    )


def detalhar(db: Session, produto_id: int) -> ProdutoDetalhe:
    produto = produto_repo.obter_ativo(db, produto_id)
    if produto is None or not produto.opcoes:
        raise NaoEncontrado(
            "Produto não encontrado.",
            [{"campo": "produto_id", "regra": "não existe ou está desativado",
              "como_corrigir": "confira o id na listagem de /produtos"}],
        )
    opcoes = sorted(produto.opcoes, key=lambda o: (_chave_tamanho(o.tamanho), o.condicao))
    estoque_total = sum(o.estoque for o in opcoes)
    em_estoque = [o for o in opcoes if o.estoque > 0]
    preco = min((o.preco for o in (em_estoque or opcoes)))
    base = _resumo(produto, estoque_total, preco, {o.tamanho for o in em_estoque})
    return ProdutoDetalhe(
        **base,
        descricao=produto.descricao,
        opcoes=[OpcaoSaida.model_validate(o) for o in opcoes],
    )
