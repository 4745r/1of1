SENHA = "uma-senha-forte-123"


def _registrar(client, email, nome="Maria Souza", senha=SENHA):
    return client.post("/auth/registro", json={"nome": nome, "email": email, "senha": senha})


def test_registro_cria_cliente_e_nao_expoe_hash(client, email_novo):
    r = _registrar(client, email_novo)
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["email"] == email_novo
    assert corpo["papel"] == "cliente"
    assert "senha" not in corpo and "senha_hash" not in corpo


def test_registro_ignora_papel_enviado_no_corpo(client, email_novo):
    r = client.post("/auth/registro", json={"nome": "Mallory", "email": email_novo, "senha": SENHA, "papel": "admin"})
    assert r.status_code == 201
    assert r.json()["papel"] == "cliente"


def test_registro_email_repetido_devolve_409(client, email_novo):
    assert _registrar(client, email_novo).status_code == 201
    r = _registrar(client, email_novo.upper())  # e-mail é normalizado
    assert r.status_code == 409
    erro = r.json()["erro"]
    assert erro["codigo"] == "conflito"
    assert erro["detalhes"][0]["campo"] == "email"


def test_registro_com_dados_invalidos_devolve_422_com_campo(client):
    r = client.post("/auth/registro", json={"nome": "A", "email": "nao-e-email", "senha": "curta"})
    assert r.status_code == 422
    campos = {d["campo"] for d in r.json()["erro"]["detalhes"]}
    assert {"nome", "email", "senha"} <= campos


def test_json_malformado_devolve_400(client):
    r = client.post("/auth/registro", content="{nome: sem aspas", headers={"Content-Type": "application/json"})
    assert r.status_code == 400
    assert r.json()["erro"]["codigo"] == "json_invalido"


def test_login_devolve_jwt_e_eu_usa_o_token(client, email_novo):
    _registrar(client, email_novo)
    r = client.post("/auth/login", json={"email": email_novo, "senha": SENHA})
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert r.json()["token_type"] == "bearer"
    eu = client.get("/auth/eu", headers={"Authorization": f"Bearer {token}"})
    assert eu.status_code == 200
    assert eu.json()["email"] == email_novo


def test_login_errado_devolve_401_com_a_mesma_mensagem(client, email_novo):
    _registrar(client, email_novo)
    senha_errada = client.post("/auth/login", json={"email": email_novo, "senha": "outra-senha-123"})
    sem_conta = client.post("/auth/login", json={"email": "ninguem@exemplo.com", "senha": SENHA})
    assert senha_errada.status_code == sem_conta.status_code == 401
    assert senha_errada.headers["www-authenticate"] == "Bearer"
    assert senha_errada.json()["erro"]["mensagem"] == sem_conta.json()["erro"]["mensagem"]


def test_rota_protegida_sem_token_ou_com_token_ruim_devolve_401(client):
    assert client.get("/auth/eu").status_code == 401
    r = client.get("/auth/eu", headers={"Authorization": "Bearer isso-nao-e-um-jwt"})
    assert r.status_code == 401
    assert r.json()["erro"]["codigo"] == "nao_autenticado"


def test_token_expirado_devolve_401(client, email_novo, monkeypatch):
    from app.config import settings
    _registrar(client, email_novo)
    monkeypatch.setattr(settings, "jwt_expire_minutes", -1)
    token = client.post("/auth/login", json={"email": email_novo, "senha": SENHA}).json()["access_token"]
    r = client.get("/auth/eu", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
    assert "expirado" in r.json()["erro"]["mensagem"].lower()


def test_admin_do_seed_loga_mas_cliente_nao_passa_em_requer_admin(client, email_novo):
    """Garante o 401 (sem token) e o 403 (cliente) numa rota exclusiva de admin."""
    from fastapi import APIRouter
    from app.dependencies import Admin
    from app.main import app

    if not any(getattr(r, "path", "") == "/_teste/admin" for r in app.routes):
        rota = APIRouter()

        @rota.get("/_teste/admin")
        def so_admin(_: Admin):
            return {"ok": True}

        app.include_router(rota)

    assert client.get("/_teste/admin").status_code == 401
    _registrar(client, email_novo)
    token = client.post("/auth/login", json={"email": email_novo, "senha": SENHA}).json()["access_token"]
    r = client.get("/_teste/admin", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403
    assert r.json()["erro"]["codigo"] == "proibido"


# ----------------------------------------------------------------- perfil
def _entrar(client, email, senha=SENHA):
    token = client.post("/auth/login", json={"email": email, "senha": senha}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_editar_perfil_troca_nome_e_email(client, email_novo):
    _registrar(client, email_novo)
    h = _entrar(client, email_novo)
    novo = "novo-" + email_novo
    r = client.patch("/auth/eu", headers=h, json={"nome": "  Maria   da Silva ", "email": novo.upper()})
    assert r.status_code == 200
    assert r.json()["nome"] == "Maria da Silva" and r.json()["email"] == novo
    # o token continua valendo (aponta para o id) e o login passa a usar o e-mail novo
    assert client.get("/auth/eu", headers=h).json()["email"] == novo
    assert client.post("/auth/login", json={"email": novo, "senha": SENHA}).status_code == 200
    # limpeza do e-mail novo
    from sqlalchemy import delete
    from app.database import SessionLocal
    from app.models import Usuario
    with SessionLocal() as db:
        db.execute(delete(Usuario).where(Usuario.email == novo))
        db.commit()


def test_editar_perfil_com_email_de_outra_conta_devolve_409(client, email_novo):
    _registrar(client, email_novo)
    h = _entrar(client, email_novo)
    r = client.patch("/auth/eu", headers=h, json={"nome": "Maria", "email": "admin@exemplo.com"})
    assert r.status_code == 409 and r.json()["erro"]["detalhes"][0]["campo"] == "email"
    # manter o próprio e-mail não é conflito
    assert client.patch("/auth/eu", headers=h, json={"nome": "Maria", "email": email_novo}).status_code == 200


def test_editar_perfil_valida_e_exige_token(client, email_novo):
    _registrar(client, email_novo)
    h = _entrar(client, email_novo)
    assert client.patch("/auth/eu", headers=h, json={"nome": "A", "email": "x"}).status_code == 422
    assert client.patch("/auth/eu", json={"nome": "Maria", "email": email_novo}).status_code == 401


def test_alterar_senha(client, email_novo):
    _registrar(client, email_novo)
    h = _entrar(client, email_novo)
    errada = client.post("/auth/eu/senha", headers=h, json={"senha_atual": "senha-errada-999", "nova_senha": "outra-senha-forte-456"})
    assert errada.status_code == 422 and errada.json()["erro"]["detalhes"][0]["campo"] == "senha_atual"
    curta = client.post("/auth/eu/senha", headers=h, json={"senha_atual": SENHA, "nova_senha": "curta"})
    assert curta.status_code == 422
    ok = client.post("/auth/eu/senha", headers=h, json={"senha_atual": SENHA, "nova_senha": "outra-senha-forte-456"})
    assert ok.status_code == 204
    assert client.post("/auth/login", json={"email": email_novo, "senha": SENHA}).status_code == 401
    assert client.post("/auth/login", json={"email": email_novo, "senha": "outra-senha-forte-456"}).status_code == 200
    assert client.post("/auth/eu/senha", json={"senha_atual": "x", "nova_senha": "outra-senha-forte-456"}).status_code == 401
