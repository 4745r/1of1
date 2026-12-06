"""Modelos do banco da loja 1/1.

Regras de modelagem da AV5 aplicadas aqui:
- valores monetários em NUMERIC(10,2), nunca FLOAT;
- item_pedido.preco_unitario guarda o preço da hora da compra;
- NOT NULL, UNIQUE, CHECK e chaves estrangeiras com ação de exclusão definida;
- produto com pedido não é apagado de verdade: é desativado (soft delete);
- índices nas colunas usadas em busca e filtro.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# Valores aceitos (usados nos CHECK do banco e, depois, nos esquemas da API).
PAPEIS = ("cliente", "admin")
CONDICOES = ("novo", "usado")
STATUS_PEDIDO = ("aguardando_pagamento", "pago", "enviado", "entregue", "cancelado")


def _em(coluna: str, valores: tuple[str, ...]) -> str:
    lista = ", ".join(f"'{v}'" for v in valores)
    return f"{coluna} IN ({lista})"


class Usuario(Base):
    __tablename__ = "usuario"
    __table_args__ = (CheckConstraint(_em("papel", PAPEIS), name="papel_valido"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    papel: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default="cliente"
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    pedidos: Mapped[list["Pedido"]] = relationship(back_populates="usuario")


class Estilo(Base):
    """High fashion, streetwear, esportivo etc. (N:N com produto)."""

    __tablename__ = "estilo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )


class TipoPeca(Base):
    """Calçados, vestuário, acessórios etc. (1:N com produto)."""

    __tablename__ = "tipo_peca"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )


# Tabela de ligação do N:N entre produto e estilo.
produto_estilo = Table(
    "produto_estilo",
    Base.metadata,
    Column(
        "produto_id",
        Integer,
        ForeignKey("produto.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "estilo_id",
        Integer,
        ForeignKey("estilo.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
    Index("ix_produto_estilo_estilo_id", "estilo_id"),
)


class Produto(Base):
    """O card (anúncio): representa o modelo da peça. Preço e estoque ficam nas opções."""

    __tablename__ = "produto"
    __table_args__ = (
        Index("ix_produto_nome", "nome"),
        Index("ix_produto_tipo_peca_id", "tipo_peca_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    marca: Mapped[str] = mapped_column(String(80), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    imagem_url: Mapped[str | None] = mapped_column(String(500))
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    tipo_peca_id: Mapped[int] = mapped_column(
        ForeignKey("tipo_peca.id", ondelete="RESTRICT"), nullable=False
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    tipo_peca: Mapped[TipoPeca] = relationship()
    estilos: Mapped[list[Estilo]] = relationship(secondary=produto_estilo)
    opcoes: Mapped[list["Opcao"]] = relationship(
        back_populates="produto", cascade="all, delete-orphan", passive_deletes=True
    )


class Opcao(Base):
    """Tamanho + condição (novo/usado) com preço e estoque próprios.

    Peça única = opção com estoque 1.
    """

    __tablename__ = "opcao"
    __table_args__ = (
        UniqueConstraint("produto_id", "tamanho", "condicao"),
        CheckConstraint("preco > 0", name="preco_positivo"),
        CheckConstraint("estoque >= 0", name="estoque_nao_negativo"),
        CheckConstraint(_em("condicao", CONDICOES), name="condicao_valida"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    produto_id: Mapped[int] = mapped_column(
        ForeignKey("produto.id", ondelete="CASCADE"), nullable=False
    )
    tamanho: Mapped[str] = mapped_column(String(10), nullable=False)
    condicao: Mapped[str] = mapped_column(String(5), nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    estoque: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )

    produto: Mapped[Produto] = relationship(back_populates="opcoes")


class Pedido(Base):
    __tablename__ = "pedido"
    __table_args__ = (
        CheckConstraint(_em("status", STATUS_PEDIDO), name="status_valido"),
        CheckConstraint("valor_total >= 0", name="valor_total_nao_negativo"),
        Index("ix_pedido_usuario_id", "usuario_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(25), nullable=False, server_default="aguardando_pagamento"
    )
    valor_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    usuario: Mapped[Usuario] = relationship(back_populates="pedidos")
    itens: Mapped[list["ItemPedido"]] = relationship(
        back_populates="pedido", cascade="all, delete-orphan", passive_deletes=True
    )


class ItemPedido(Base):
    __tablename__ = "item_pedido"
    __table_args__ = (
        UniqueConstraint("pedido_id", "opcao_id"),
        CheckConstraint("quantidade > 0", name="quantidade_positiva"),
        CheckConstraint("preco_unitario > 0", name="preco_unitario_positivo"),
        Index("ix_item_pedido_opcao_id", "opcao_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pedido_id: Mapped[int] = mapped_column(
        ForeignKey("pedido.id", ondelete="CASCADE"), nullable=False
    )
    opcao_id: Mapped[int] = mapped_column(
        ForeignKey("opcao.id", ondelete="RESTRICT"), nullable=False
    )
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    # Preço praticado no momento da compra: mudar o preço da opção depois
    # não altera pedidos antigos.
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    pedido: Mapped[Pedido] = relationship(back_populates="itens")
    opcao: Mapped[Opcao] = relationship()
