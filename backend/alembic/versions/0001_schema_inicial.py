"""schema inicial da loja 1/1

Cria todas as tabelas com as restrições no próprio banco (NOT NULL, UNIQUE,
CHECK e chaves estrangeiras com ação de exclusão definida) e os índices de
busca e filtro.

Revision ID: 0001
Revises:
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('estilo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=60), nullable=False),
    sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_estilo')),
    sa.UniqueConstraint('nome', name=op.f('uq_estilo_nome'))
    )
    op.create_table('tipo_peca',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=60), nullable=False),
    sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tipo_peca')),
    sa.UniqueConstraint('nome', name=op.f('uq_tipo_peca_nome'))
    )
    op.create_table('usuario',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('senha_hash', sa.String(length=255), nullable=False),
    sa.Column('papel', sa.String(length=10), server_default='cliente', nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("papel IN ('cliente', 'admin')", name=op.f('ck_usuario_papel_valido')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_usuario')),
    sa.UniqueConstraint('email', name=op.f('uq_usuario_email'))
    )
    op.create_table('pedido',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=25), server_default='aguardando_pagamento', nullable=False),
    sa.Column('valor_total', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('aguardando_pagamento', 'pago', 'enviado', 'entregue', 'cancelado')", name=op.f('ck_pedido_status_valido')),
    sa.CheckConstraint('valor_total >= 0', name=op.f('ck_pedido_valor_total_nao_negativo')),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuario.id'], name=op.f('fk_pedido_usuario_id_usuario'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pedido'))
    )
    op.create_index('ix_pedido_usuario_id', 'pedido', ['usuario_id'], unique=False)
    op.create_table('produto',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=160), nullable=False),
    sa.Column('marca', sa.String(length=80), nullable=False),
    sa.Column('descricao', sa.Text(), server_default='', nullable=False),
    sa.Column('imagem_url', sa.String(length=500), nullable=True),
    sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('tipo_peca_id', sa.Integer(), nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['tipo_peca_id'], ['tipo_peca.id'], name=op.f('fk_produto_tipo_peca_id_tipo_peca'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_produto'))
    )
    op.create_index('ix_produto_nome', 'produto', ['nome'], unique=False)
    op.create_index('ix_produto_tipo_peca_id', 'produto', ['tipo_peca_id'], unique=False)
    op.create_table('opcao',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('produto_id', sa.Integer(), nullable=False),
    sa.Column('tamanho', sa.String(length=10), nullable=False),
    sa.Column('condicao', sa.String(length=5), nullable=False),
    sa.Column('preco', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('estoque', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint("condicao IN ('novo', 'usado')", name=op.f('ck_opcao_condicao_valida')),
    sa.CheckConstraint('estoque >= 0', name=op.f('ck_opcao_estoque_nao_negativo')),
    sa.CheckConstraint('preco > 0', name=op.f('ck_opcao_preco_positivo')),
    sa.ForeignKeyConstraint(['produto_id'], ['produto.id'], name=op.f('fk_opcao_produto_id_produto'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_opcao')),
    sa.UniqueConstraint('produto_id', 'tamanho', 'condicao', name=op.f('uq_opcao_produto_id_tamanho_condicao'))
    )
    op.create_table('produto_estilo',
    sa.Column('produto_id', sa.Integer(), nullable=False),
    sa.Column('estilo_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['estilo_id'], ['estilo.id'], name=op.f('fk_produto_estilo_estilo_id_estilo'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['produto_id'], ['produto.id'], name=op.f('fk_produto_estilo_produto_id_produto'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('produto_id', 'estilo_id', name=op.f('pk_produto_estilo'))
    )
    op.create_index('ix_produto_estilo_estilo_id', 'produto_estilo', ['estilo_id'], unique=False)
    op.create_table('item_pedido',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pedido_id', sa.Integer(), nullable=False),
    sa.Column('opcao_id', sa.Integer(), nullable=False),
    sa.Column('quantidade', sa.Integer(), nullable=False),
    sa.Column('preco_unitario', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.CheckConstraint('preco_unitario > 0', name=op.f('ck_item_pedido_preco_unitario_positivo')),
    sa.CheckConstraint('quantidade > 0', name=op.f('ck_item_pedido_quantidade_positiva')),
    sa.ForeignKeyConstraint(['opcao_id'], ['opcao.id'], name=op.f('fk_item_pedido_opcao_id_opcao'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['pedido_id'], ['pedido.id'], name=op.f('fk_item_pedido_pedido_id_pedido'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_item_pedido')),
    sa.UniqueConstraint('pedido_id', 'opcao_id', name=op.f('uq_item_pedido_pedido_id_opcao_id'))
    )
    op.create_index('ix_item_pedido_opcao_id', 'item_pedido', ['opcao_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_item_pedido_opcao_id', table_name='item_pedido')
    op.drop_table('item_pedido')
    op.drop_index('ix_produto_estilo_estilo_id', table_name='produto_estilo')
    op.drop_table('produto_estilo')
    op.drop_table('opcao')
    op.drop_index('ix_produto_tipo_peca_id', table_name='produto')
    op.drop_index('ix_produto_nome', table_name='produto')
    op.drop_table('produto')
    op.drop_index('ix_pedido_usuario_id', table_name='pedido')
    op.drop_table('pedido')
    op.drop_table('usuario')
    op.drop_table('tipo_peca')
    op.drop_table('estilo')
