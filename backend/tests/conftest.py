"""Testes da API contra o PostgreSQL real (migrations aplicadas + seed rodado)."""
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.database import SessionLocal
from app.main import app
from app.models import Produto, Usuario


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def email_novo():
    """E-mail único; a conta criada no teste é apagada no final."""
    email = f"teste-{uuid.uuid4().hex[:10]}@exemplo.com"
    yield email
    with SessionLocal() as db:
        db.execute(delete(Usuario).where(Usuario.email == email))
        db.commit()


@pytest.fixture
def produto_ativo_id():
    with SessionLocal() as db:
        return db.scalars(select(Produto.id).where(Produto.ativo.is_(True)).order_by(Produto.id)).first()


# ----------------------------------------------------------------- pedidos
from decimal import Decimal  # noqa: E402

from sqlalchemy import select as _select  # noqa: E402

from app.models import ItemPedido, Opcao, Pedido, TipoPeca  # noqa: E402
from app.security import gerar_hash  # noqa: E402

SENHA = "uma-senha-forte-123"


def _criar_usuario(db, email, papel="cliente"):
    u = Usuario(nome="Teste", email=email, senha_hash=gerar_hash(SENHA), papel=papel)
    db.add(u)
    db.commit()
    return u.id


def _apagar_usuario(email):
    with SessionLocal() as db:
        uid = db.scalar(_select(Usuario.id).where(Usuario.email == email))
        if uid:
            db.execute(delete(Pedido).where(Pedido.usuario_id == uid))  # itens vão em cascata
            db.execute(delete(Usuario).where(Usuario.id == uid))
            db.commit()


def _token(client, email):
    r = client.post("/auth/login", json={"email": email, "senha": SENHA})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def cliente(client):
    email = f"cli-{uuid.uuid4().hex[:10]}@exemplo.com"
    with SessionLocal() as db:
        _criar_usuario(db, email)
    yield {"email": email, "h": _token(client, email)}
    _apagar_usuario(email)


@pytest.fixture
def cliente2(client):
    email = f"cli-{uuid.uuid4().hex[:10]}@exemplo.com"
    with SessionLocal() as db:
        _criar_usuario(db, email)
    yield {"email": email, "h": _token(client, email)}
    _apagar_usuario(email)


@pytest.fixture
def admin(client):
    email = f"adm-{uuid.uuid4().hex[:10]}@exemplo.com"
    with SessionLocal() as db:
        _criar_usuario(db, email, papel="admin")
    yield {"email": email, "h": _token(client, email)}
    _apagar_usuario(email)


@pytest.fixture
def loja():
    """Produto de teste só para esta função, com opções de estoque controlado.

    unica: estoque 1 (peça única) · dupla: estoque 2 · zerada: estoque 0.
    Apaga tudo no final (os pedidos dos clientes de teste já foram apagados antes).
    """
    marca = uuid.uuid4().hex[:8]
    with SessionLocal() as db:
        tipo = db.scalars(_select(TipoPeca)).first()
        p = Produto(nome=f"Peça de teste {marca}", marca=marca, tipo_peca_id=tipo.id)
        p.opcoes = [
            Opcao(tamanho="M", condicao="usado", preco=Decimal("100.50"), estoque=1),
            Opcao(tamanho="G", condicao="novo", preco=Decimal("200.00"), estoque=2),
            Opcao(tamanho="P", condicao="novo", preco=Decimal("50.00"), estoque=0),
        ]
        db.add(p)
        db.commit()
        info = {
            "produto_id": p.id,
            "unica": next(o.id for o in p.opcoes if o.tamanho == "M"),
            "dupla": next(o.id for o in p.opcoes if o.tamanho == "G"),
            "zerada": next(o.id for o in p.opcoes if o.tamanho == "P"),
        }
    yield info
    with SessionLocal() as db:
        # pedidos que ainda sobraram apontando para as opções (de outros usuários de teste)
        ids = [info["unica"], info["dupla"], info["zerada"]]
        pedidos = db.scalars(_select(ItemPedido.pedido_id).where(ItemPedido.opcao_id.in_(ids))).all()
        if pedidos:
            db.execute(delete(Pedido).where(Pedido.id.in_(set(pedidos))))
        db.execute(delete(Produto).where(Produto.id == info["produto_id"]))
        db.commit()


def estoque_de(opcao_id: int) -> int:
    with SessionLocal() as db:
        return db.scalar(_select(Opcao.estoque).where(Opcao.id == opcao_id))


# ------------------------------------------------------------- CRUD admin
from app.models import Estilo  # noqa: E402


@pytest.fixture
def marca_teste():
    """Prefixo único para tudo que o teste criar; apaga ao final, na ordem certa."""
    marca = f"zz-teste-{uuid.uuid4().hex[:8]}"
    yield marca
    with SessionLocal() as db:
        produtos = db.scalars(_select(Produto.id).where(Produto.marca == marca)).all()
        if produtos:
            pedidos = db.scalars(
                _select(ItemPedido.pedido_id).join(Opcao, Opcao.id == ItemPedido.opcao_id)
                .where(Opcao.produto_id.in_(produtos))
            ).all()
            if pedidos:
                db.execute(delete(Pedido).where(Pedido.id.in_(set(pedidos))))
            db.execute(delete(Produto).where(Produto.id.in_(produtos)))
        db.execute(delete(Estilo).where(Estilo.nome.like(f"{marca}%")))
        db.execute(delete(TipoPeca).where(TipoPeca.nome.like(f"{marca}%")))
        db.commit()
