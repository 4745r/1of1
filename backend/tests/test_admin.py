"""CRUD do admin: categorias (RF03), produtos e opções (RF04) e controle de estoque."""
import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Produto
from tests.conftest import estoque_de


# ------------------------------------------------------------ autorização
ROTAS_ADMIN = [
    ("GET", "/admin/produtos", None),
    ("GET", "/admin/produtos/1", None),
    ("GET", "/admin/estilos", None),
    ("GET", "/admin/tipos-peca", None),
    ("POST", "/estilos", {"nome": "Qualquer"}),
    ("PUT", "/estilos/1", {"nome": "Qualquer", "ativo": True}),
    ("DELETE", "/estilos/1", None),
    ("POST", "/tipos-peca", {"nome": "Qualquer"}),
    ("PUT", "/tipos-peca/1", {"nome": "Qualquer", "ativo": True}),
    ("DELETE", "/tipos-peca/1", None),
    ("POST", "/produtos", {"nome": "x"}),
    ("PUT", "/produtos/1", {"nome": "x"}),
    ("DELETE", "/produtos/1", None),
    ("POST", "/produtos/1/opcoes", {"tamanho": "M"}),
    ("PUT", "/opcoes/1", {"preco": "1.00", "estoque": 1}),
    ("DELETE", "/opcoes/1", None),
]


@pytest.mark.parametrize("metodo,caminho,corpo", ROTAS_ADMIN)
def test_toda_rota_de_admin_devolve_401_sem_token_e_403_para_cliente(client, cliente, metodo, caminho, corpo):
    sem = client.request(metodo, caminho, json=corpo)
    assert sem.status_code == 401, (metodo, caminho)
    com_cliente = client.request(metodo, caminho, json=corpo, headers=cliente["h"])
    assert com_cliente.status_code == 403, (metodo, caminho)


# ------------------------------------------------------------- categorias
@pytest.mark.parametrize("caminho", ["estilos", "tipos-peca"])
def test_crud_de_categoria_com_nome_unico_e_desativacao(client, admin, marca_teste, caminho):
    h = admin["h"]
    nome = f"{marca_teste} Novo"
    criada = client.post(f"/{caminho}", headers=h, json={"nome": nome})
    assert criada.status_code == 201 and criada.json()["ativo"] is True
    cid = criada.json()["id"]

    # nome único, sem diferenciar maiúsculas
    repetida = client.post(f"/{caminho}", headers=h, json={"nome": nome.upper()})
    assert repetida.status_code == 409 and repetida.json()["erro"]["detalhes"][0]["campo"] == "nome"

    # editar
    novo_nome = f"{marca_teste} Editado"
    assert client.put(f"/{caminho}/{cid}", headers=h, json={"nome": novo_nome, "ativo": True}).json()["nome"] == novo_nome

    # editar para o nome de outra categoria existente → 409
    outra = client.post(f"/{caminho}", headers=h, json={"nome": f"{marca_teste} Outra"}).json()
    assert client.put(f"/{caminho}/{outra['id']}", headers=h, json={"nome": novo_nome, "ativo": True}).status_code == 409

    # desativar: some da lista pública, continua na do admin
    assert client.delete(f"/{caminho}/{cid}", headers=h).status_code == 204
    assert client.delete(f"/{caminho}/{cid}", headers=h).status_code == 204  # idempotente
    publicos = [c["id"] for c in client.get(f"/{caminho}").json()]
    assert cid not in publicos
    do_admin = {c["id"]: c for c in client.get(f"/admin/{caminho}", headers=h).json()}
    assert do_admin[cid]["ativo"] is False

    # reativar
    assert client.put(f"/{caminho}/{cid}", headers=h, json={"nome": novo_nome, "ativo": True}).json()["ativo"] is True
    assert cid in [c["id"] for c in client.get(f"/{caminho}").json()]


def test_categoria_validacao_e_404(client, admin):
    h = admin["h"]
    assert client.post("/estilos", headers=h, json={"nome": " "}).status_code == 422
    assert client.post("/estilos", headers=h, json={}).status_code == 422
    assert client.put("/estilos/99999999", headers=h, json={"nome": "Nada", "ativo": True}).status_code == 404
    assert client.delete("/tipos-peca/99999999", headers=h).status_code == 404


# --------------------------------------------------------------- produtos
def _corpo(marca, tipo_id, estilo_ids=(), **extra):
    corpo = {
        "nome": f"Peça {marca}", "marca": marca, "descricao": "Descrição de teste.",
        "imagem_url": "https://placehold.co/600x750?text=teste", "tipo_peca_id": tipo_id,
        "estilo_ids": list(estilo_ids),
        "opcoes": [{"tamanho": "m", "condicao": "usado", "preco": "129.90", "estoque": 1},
                   {"tamanho": "G", "condicao": "novo", "preco": "199.00", "estoque": 3}],
    }
    corpo.update(extra)
    return corpo


@pytest.fixture
def ids_base(client):
    tipo = client.get("/tipos-peca").json()[0]["id"]
    estilos = [e["id"] for e in client.get("/estilos").json()[:2]]
    return tipo, estilos


def test_criar_produto_aparece_no_catalogo_com_preco_exato(client, admin, marca_teste, ids_base):
    tipo, estilos = ids_base
    r = client.post("/produtos", headers=admin["h"], json=_corpo(marca_teste, tipo, estilos))
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["ativo"] is True and p["estoque_total"] == 4
    assert [o["tamanho"] for o in p["opcoes"]] == ["M", "G"]  # normalizado em maiúsculas e ordenado
    assert p["opcoes"][0]["preco"] == "129.90"
    assert len(p["estilos"]) == 2
    publico = client.get(f"/produtos/{p['id']}")
    assert publico.status_code == 200 and publico.json()["preco_a_partir"] == "129.90"
    assert client.get("/produtos", params={"busca": marca_teste}).json()["total"] == 1


@pytest.mark.parametrize("ajuste,campo", [
    ({"opcoes": [{"tamanho": "M", "condicao": "novo", "preco": "0", "estoque": 1}]}, "opcoes.0.preco"),
    ({"opcoes": [{"tamanho": "M", "condicao": "novo", "preco": "-10.00", "estoque": 1}]}, "opcoes.0.preco"),
    ({"opcoes": [{"tamanho": "M", "condicao": "novo", "preco": "10.00", "estoque": -1}]}, "opcoes.0.estoque"),
    ({"opcoes": [{"tamanho": "M", "condicao": "novo", "preco": "10.005", "estoque": 1}]}, "opcoes.0.preco"),
    ({"opcoes": [{"tamanho": "M", "condicao": "seminovo", "preco": "10.00", "estoque": 1}]}, "opcoes.0.condicao"),
    ({"opcoes": []}, "opcoes"),
    ({"opcoes": [{"tamanho": "M", "condicao": "novo", "preco": "10.00", "estoque": 1},
                 {"tamanho": "m", "condicao": "novo", "preco": "11.00", "estoque": 1}]}, "opcoes"),
    ({"imagem_url": "javascript:alert(1)"}, "imagem_url"),
    ({"imagem_url": "//outro-site.com/foto.jpg"}, "imagem_url"),
    ({"imagem_url": "/produtos/../segredo.jpg"}, "imagem_url"),
    ({"nome": " "}, "nome"),
])
def test_validacao_do_produto_devolve_422_apontando_o_campo(client, admin, marca_teste, ids_base, ajuste, campo):
    tipo, estilos = ids_base
    r = client.post("/produtos", headers=admin["h"], json=_corpo(marca_teste, tipo, estilos, **ajuste))
    assert r.status_code == 422, r.text
    assert campo in {d["campo"] for d in r.json()["erro"]["detalhes"]}
    assert client.get("/produtos", params={"busca": marca_teste}).json()["total"] == 0  # nada foi gravado


def test_referencias_invalidas_e_categoria_desativada_devolvem_422(client, admin, marca_teste, ids_base):
    tipo, _ = ids_base
    h = admin["h"]
    assert client.post("/produtos", headers=h, json=_corpo(marca_teste, 99999999)).status_code == 422
    assert client.post("/produtos", headers=h, json=_corpo(marca_teste, tipo, [99999999])).status_code == 422
    estilo = client.post("/estilos", headers=h, json={"nome": f"{marca_teste} Velho"}).json()
    client.delete(f"/estilos/{estilo['id']}", headers=h)
    r = client.post("/produtos", headers=h, json=_corpo(marca_teste, tipo, [estilo["id"]]))
    assert r.status_code == 422 and r.json()["erro"]["detalhes"][0]["regra"] == "estilo desativado"


def test_editar_produto_troca_dados_tipo_e_estilos(client, admin, marca_teste, ids_base):
    tipo, estilos = ids_base
    h = admin["h"]
    pid = client.post("/produtos", headers=h, json=_corpo(marca_teste, tipo, estilos)).json()["id"]
    novo_tipo = client.get("/tipos-peca").json()[-1]["id"]
    r = client.put(f"/produtos/{pid}", headers=h, json={
        "nome": "Nome novo", "marca": marca_teste, "descricao": "Outra", "imagem_url": None,
        "tipo_peca_id": novo_tipo, "estilo_ids": estilos[:1], "ativo": True})
    assert r.status_code == 200
    p = r.json()
    assert p["nome"] == "Nome novo" and p["tipo_peca"]["id"] == novo_tipo
    assert [e["id"] for e in p["estilos"]] == estilos[:1] and p["imagem_url"] is None
    assert len(p["opcoes"]) == 2  # editar o produto não mexe nas opções
    assert client.put("/produtos/99999999", headers=h, json={**r.json(), "tipo_peca_id": tipo,
                                                              "estilo_ids": []}).status_code == 404


def test_desativar_e_soft_delete_nunca_apaga_de_verdade(client, admin, cliente, marca_teste, ids_base):
    tipo, estilos = ids_base
    h = admin["h"]
    p = client.post("/produtos", headers=h, json=_corpo(marca_teste, tipo, estilos)).json()
    compra = client.post("/pedidos", headers=cliente["h"],
                         json={"itens": [{"opcao_id": p["opcoes"][0]["id"], "quantidade": 1}]})
    assert compra.status_code == 201

    assert client.delete(f"/produtos/{p['id']}", headers=h).status_code == 204
    assert client.get(f"/produtos/{p['id']}").status_code == 404  # sumiu do catálogo
    assert client.get("/produtos", params={"busca": marca_teste}).json()["total"] == 0
    with SessionLocal() as db:  # mas continua no banco
        assert db.scalar(select(Produto.ativo).where(Produto.id == p["id"])) is False
    # e o pedido antigo continua mostrando a peça
    meu = client.get(f"/pedidos/{compra.json()['id']}", headers=cliente["h"]).json()
    assert meu["itens"][0]["nome"] == p["nome"]
    # o admin ainda enxerga e consegue reativar
    assert client.get(f"/admin/produtos/{p['id']}", headers=h).json()["ativo"] is False
    inativos = client.get("/admin/produtos", headers=h, params={"ativo": "false", "busca": marca_teste}).json()
    assert [i["id"] for i in inativos["itens"]] == [p["id"]]
    reativado = client.put(f"/produtos/{p['id']}", headers=h, json={
        "nome": p["nome"], "marca": marca_teste, "descricao": "", "imagem_url": None,
        "tipo_peca_id": tipo, "estilo_ids": estilos, "ativo": True})
    assert reativado.json()["ativo"] is True and client.get(f"/produtos/{p['id']}").status_code == 200


def test_listagem_do_admin_traz_desativados_com_filtros_e_paginacao(client, admin, marca_teste, ids_base):
    tipo, estilos = ids_base
    h = admin["h"]
    for i in range(3):
        client.post("/produtos", headers=h, json=_corpo(marca_teste, tipo, estilos, nome=f"Peça {i}"))
    pagina = client.get("/admin/produtos", headers=h, params={"busca": "Peça", "tamanho_pagina": 2})
    assert pagina.status_code == 200 and pagina.json()["tamanho_pagina"] == 2
    todos = client.get("/admin/produtos", headers=h, params={"tamanho_pagina": 100}).json()
    assert todos["total"] >= 18 and "n_opcoes" in todos["itens"][0] and "estoque_total" in todos["itens"][0]
    assert client.get("/admin/produtos", headers=h, params={"pagina": 0}).status_code == 422


# ----------------------------------------------------------------- opções
def test_opcoes_adicionar_ajustar_estoque_e_apagar(client, admin, cliente, marca_teste, ids_base):
    tipo, estilos = ids_base
    h = admin["h"]
    p = client.post("/produtos", headers=h, json=_corpo(marca_teste, tipo, estilos)).json()
    pid, op_m, op_g = p["id"], p["opcoes"][0]["id"], p["opcoes"][1]["id"]

    nova = client.post(f"/produtos/{pid}/opcoes", headers=h,
                       json={"tamanho": "gg", "condicao": "novo", "preco": "250.00", "estoque": 2})
    assert nova.status_code == 201 and nova.json()["tamanho"] == "GG"
    repetida = client.post(f"/produtos/{pid}/opcoes", headers=h,
                           json={"tamanho": "G", "condicao": "novo", "preco": "1.00", "estoque": 1})
    assert repetida.status_code == 409
    assert client.post("/produtos/99999999/opcoes", headers=h,
                       json={"tamanho": "P", "condicao": "novo", "preco": "1.00", "estoque": 1}).status_code == 404

    # controle de estoque: valor absoluto, aparece no catálogo público
    r = client.put(f"/opcoes/{op_g}", headers=h, json={"preco": "210.50", "estoque": 7})
    assert r.status_code == 200 and r.json()["estoque"] == 7 and r.json()["preco"] == "210.50"
    assert estoque_de(op_g) == 7
    ruim = client.put(f"/opcoes/{op_g}", headers=h, json={"preco": "0", "estoque": -1})
    assert ruim.status_code == 422 and estoque_de(op_g) == 7
    assert client.put("/opcoes/99999999", headers=h, json={"preco": "1.00", "estoque": 1}).status_code == 404

    # zerar o estoque de tudo deixa o produto esgotado no catálogo
    for oid in (op_m, op_g, nova.json()["id"]):
        client.put(f"/opcoes/{oid}", headers=h, json={"preco": "100.00", "estoque": 0})
    assert client.get(f"/produtos/{pid}").json()["esgotado"] is True

    # apagar opção nunca vendida funciona; vendida é bloqueada (409)
    client.put(f"/opcoes/{op_m}", headers=h, json={"preco": "100.00", "estoque": 1})
    assert client.post("/pedidos", headers=cliente["h"],
                       json={"itens": [{"opcao_id": op_m, "quantidade": 1}]}).status_code == 201
    vendida = client.delete(f"/opcoes/{op_m}", headers=h)
    assert vendida.status_code == 409 and "já foi vendida" in vendida.json()["erro"]["mensagem"]
    assert client.delete(f"/opcoes/{op_g}", headers=h).status_code == 204
    assert client.delete(f"/opcoes/{op_g}", headers=h).status_code == 404


def test_produto_aceita_caminho_local_de_foto(client, admin, marca_teste, ids_base):
    tipo, estilos = ids_base
    r = client.post("/produtos", headers=admin["h"],
                    json=_corpo(marca_teste, tipo, estilos, imagem_url="/produtos/foto-teste.jpg"))
    assert r.status_code == 201, r.text
    assert r.json()["imagem_url"] == "/produtos/foto-teste.jpg"
