"""Regras de negócio de pedidos: fechamento transacional e mudança de status."""
import math
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflito, DadosInvalidos, NaoEncontrado
from app.models import ItemPedido, Pedido, Usuario
from app.repositories import pedido_repo
from app.schemas.pedido import (
    ItemPedidoSaida,
    PedidoAdminSaida,
    PedidoEntrada,
    PedidoPagina,
    PedidoSaida,
)

CENTAVOS = Decimal("0.01")

# Transições permitidas. Cancelar só antes de enviar.
TRANSICOES: dict[str, set[str]] = {
    "aguardando_pagamento": {"pago", "cancelado"},
    "pago": {"enviado", "cancelado"},
    "enviado": {"entregue"},
    "entregue": set(),
    "cancelado": set(),
}


def _descrever(opcao) -> str:
    return f"{opcao.produto.nome} ({opcao.tamanho}, {opcao.condicao})"


# ---------------------------------------------------------------- fechamento
def fechar_pedido(db: Session, usuario: Usuario, dados: PedidoEntrada) -> Pedido:
    """Cria pedido + itens e baixa o estoque em UMA transação.

    Tudo ou nada: se qualquer peça não tiver estoque, nada é gravado e a API
    responde 409 listando cada peça problemática. Preço e total vêm do banco.
    """
    ids = [i.opcao_id for i in dados.itens]
    opcoes = {o.id: o for o in pedido_repo.opcoes_bloqueadas(db, ids)}

    inexistentes = [i for i in ids if i not in opcoes]
    if inexistentes:
        db.rollback()
        raise DadosInvalidos(
            "Há itens que não existem na loja.",
            [{"campo": "itens", "opcao_id": i, "regra": "opção inexistente",
              "como_corrigir": "atualize a sacola a partir do catálogo"} for i in inexistentes],
        )

    conflitos = []
    for item in dados.itens:
        opcao = opcoes[item.opcao_id]
        if not opcao.produto.ativo or opcao.estoque == 0:
            conflitos.append({
                "campo": "itens", "opcao_id": opcao.id, "peca": _descrever(opcao),
                "regra": "peça esgotada", "pedido": item.quantidade, "disponivel": 0,
                "como_corrigir": "remova esta peça da sacola",
            })
        elif item.quantidade > opcao.estoque:
            conflitos.append({
                "campo": "itens", "opcao_id": opcao.id, "peca": _descrever(opcao),
                "regra": "quantidade acima do estoque", "pedido": item.quantidade,
                "disponivel": opcao.estoque,
                "como_corrigir": f"reduza para no máximo {opcao.estoque}",
            })
    if conflitos:
        db.rollback()
        if len(conflitos) == 1:
            c = conflitos[0]
            motivo = ("acabou antes de você finalizar" if c["regra"] == "peça esgotada"
                      else f"tem só {c['disponivel']} unidade(s) em estoque")
            mensagem = f"A peça \"{c['peca']}\" {motivo}. Nenhum item do pedido foi gravado."
        else:
            mensagem = (f"{len(conflitos)} peças da sacola não estão mais disponíveis na quantidade pedida. "
                        "Nenhum item do pedido foi gravado.")
        raise Conflito(mensagem, conflitos)

    pedido = Pedido(usuario_id=usuario.id, valor_total=Decimal("0.00"))
    total = Decimal("0.00")
    for item in dados.itens:
        opcao = opcoes[item.opcao_id]
        opcao.estoque -= item.quantidade
        total += opcao.preco * item.quantidade
        pedido.itens.append(
            ItemPedido(opcao_id=opcao.id, quantidade=item.quantidade, preco_unitario=opcao.preco)
        )
    pedido.valor_total = total.quantize(CENTAVOS)

    try:
        db.add(pedido)
        db.commit()
    except IntegrityError:  # última defesa: os CHECK do banco
        db.rollback()
        raise Conflito("Não foi possível fechar o pedido agora. Tente novamente.")
    return obter_pedido_completo(db, pedido.id)


def obter_pedido_completo(db: Session, pedido_id: int) -> Pedido:
    pedido = pedido_repo.obter(db, pedido_id)
    assert pedido is not None
    return pedido


# ------------------------------------------------------------------ consultas
def pedidos_do_usuario(db: Session, usuario: Usuario) -> list[Pedido]:
    return pedido_repo.listar_do_usuario(db, usuario.id)


def detalhar(db: Session, usuario: Usuario, pedido_id: int) -> Pedido:
    pedido = pedido_repo.obter(db, pedido_id)
    # Pedido de outra pessoa responde 404, igual a "não existe": não revela que existe.
    if pedido is None or (usuario.papel != "admin" and pedido.usuario_id != usuario.id):
        raise NaoEncontrado(
            "Pedido não encontrado.",
            [{"campo": "pedido_id", "regra": "não existe ou não pertence a você"}],
        )
    return pedido


def listar_todos(db: Session, *, status: str | None, pagina: int, tamanho_pagina: int) -> PedidoPagina:
    pedidos, total = pedido_repo.listar_todos(
        db, status=status, pagina=pagina, tamanho_pagina=tamanho_pagina
    )
    return PedidoPagina(
        itens=[para_admin(p) for p in pedidos],
        total=total,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
        paginas=math.ceil(total / tamanho_pagina) if total else 0,
    )


# ------------------------------------------------------------ status (admin)
def alterar_status(db: Session, pedido_id: int, novo: str) -> Pedido:
    pedido = pedido_repo.obter_bloqueado(db, pedido_id)
    if pedido is None:
        db.rollback()
        raise NaoEncontrado("Pedido não encontrado.", [{"campo": "pedido_id", "regra": "não existe"}])

    permitidos = TRANSICOES[pedido.status]
    if novo not in permitidos:
        atual = pedido.status
        db.rollback()
        como = (f"a partir de '{atual}' só é possível ir para: {', '.join(sorted(permitidos))}"
                if permitidos else f"o pedido já está em '{atual}', que é um estado final")
        raise Conflito(
            f"Não é possível mudar o pedido de '{atual}' para '{novo}'.",
            [{"campo": "status", "regra": "transição não permitida", "como_corrigir": como}],
        )

    if novo == "cancelado":
        # Cancelar devolve as peças ao estoque, na mesma transação.
        opcoes = {o.id: o for o in pedido_repo.opcoes_bloqueadas(db, [i.opcao_id for i in pedido.itens])}
        for item in pedido.itens:
            opcoes[item.opcao_id].estoque += item.quantidade

    pedido.status = novo
    db.commit()
    return obter_pedido_completo(db, pedido_id)


# ------------------------------------------------------------------ saídas
def _itens_saida(pedido: Pedido) -> list[ItemPedidoSaida]:
    return [
        ItemPedidoSaida(
            opcao_id=i.opcao_id,
            produto_id=i.opcao.produto_id,
            nome=i.opcao.produto.nome,
            marca=i.opcao.produto.marca,
            imagem_url=i.opcao.produto.imagem_url,
            tamanho=i.opcao.tamanho,
            condicao=i.opcao.condicao,
            quantidade=i.quantidade,
            preco_unitario=i.preco_unitario,
            subtotal=(i.preco_unitario * i.quantidade).quantize(CENTAVOS),
        )
        for i in sorted(pedido.itens, key=lambda x: x.id)
    ]


def para_saida(pedido: Pedido) -> PedidoSaida:
    return PedidoSaida(
        id=pedido.id, status=pedido.status, valor_total=pedido.valor_total,
        criado_em=pedido.criado_em, itens=_itens_saida(pedido),
    )


def para_admin(pedido: Pedido) -> PedidoAdminSaida:
    return PedidoAdminSaida(
        id=pedido.id, status=pedido.status, valor_total=pedido.valor_total,
        criado_em=pedido.criado_em, itens=_itens_saida(pedido),
        cliente_id=pedido.usuario_id, cliente_nome=pedido.usuario.nome,
        cliente_email=pedido.usuario.email,
    )
