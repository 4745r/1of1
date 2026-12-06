from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from sqlalchemy import select, update

from app.database import SessionLocal
from app.models import Opcao, Pedido
from tests.conftest import estoque_de


def _fechar(client, headers, *itens):
    return client.post(
        "/pedidos",
        headers=headers,
        json={"itens": [{"opcao_id": o, "quantidade": q} for o, q in itens]},
    )


def _qtd_pedidos(email_ou_none=None):
    with SessionLocal() as db:
        return len(db.scalars(select(Pedido.id)).all())


# ------------------------------------------------------------- fechamento
def test_fechar_pedido_calcula_total_no_servidor_e_baixa_estoque(client, cliente, loja):
    r = client.post(
        "/pedidos",
        headers=cliente["h"],
        # preco e valor_total enviados pelo cliente NÃO são confiáveis e são ignorados
        json={"valor_total": "0.01",
              "itens": [{"opcao_id": loja["unica"], "quantidade": 1, "preco": "0.01"},
                        {"opcao_id": loja["dupla"], "quantidade": 2, "preco_unitario": "0.01"}]},
    )
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["status"] == "aguardando_pagamento"
    assert Decimal(p["valor_total"]) == Decimal("100.50") + 2 * Decimal("200.00")  # 500.50
    assert {i["opcao_id"]: Decimal(i["preco_unitario"]) for i in p["itens"]} == {
        loja["unica"]: Decimal("100.50"), loja["dupla"]: Decimal("200.00")}
    assert estoque_de(loja["unica"]) == 0 and estoque_de(loja["dupla"]) == 0


def test_pedido_sem_token_devolve_401(client, loja):
    assert _fechar(client, {}, (loja["unica"], 1)).status_code == 401
    assert estoque_de(loja["unica"]) == 1


def test_quantidade_acima_do_estoque_devolve_409_e_nao_grava_nada(client, cliente, loja):
    antes = _qtd_pedidos()
    r = _fechar(client, cliente["h"], (loja["dupla"], 3))
    assert r.status_code == 409
    erro = r.json()["erro"]
    assert erro["codigo"] == "conflito"
    assert erro["detalhes"][0]["disponivel"] == 2 and "G" in erro["detalhes"][0]["peca"]
    assert estoque_de(loja["dupla"]) == 2
    assert _qtd_pedidos() == antes


def test_tudo_ou_nada_um_item_sem_estoque_cancela_o_pedido_inteiro(client, cliente, loja):
    antes = _qtd_pedidos()
    r = _fechar(client, cliente["h"], (loja["unica"], 1), (loja["zerada"], 1))
    assert r.status_code == 409
    d = r.json()["erro"]["detalhes"]
    assert len(d) == 1 and d[0]["regra"] == "peça esgotada" and d[0]["opcao_id"] == loja["zerada"]
    assert "acabou antes" in r.json()["erro"]["mensagem"]
    assert estoque_de(loja["unica"]) == 1  # o item bom também não foi baixado
    assert _qtd_pedidos() == antes


def test_peca_unica_disputada_por_dois_clientes_so_um_leva(client, cliente, cliente2, loja):
    barreira = Barrier(2)

    def comprar(headers):
        barreira.wait()
        return _fechar(client, headers, (loja["unica"], 1)).status_code

    with ThreadPoolExecutor(max_workers=2) as ex:
        resultados = sorted(ex.map(comprar, [cliente["h"], cliente2["h"]]))
    assert resultados == [201, 409]
    assert estoque_de(loja["unica"]) == 0  # nunca negativo


def test_sacola_invalida_devolve_422(client, cliente, loja):
    h = cliente["h"]
    assert client.post("/pedidos", headers=h, json={"itens": []}).status_code == 422
    assert _fechar(client, h, (loja["dupla"], 0)).status_code == 422
    repetido = _fechar(client, h, (loja["dupla"], 1), (loja["dupla"], 1))
    assert repetido.status_code == 422
    inexistente = _fechar(client, h, (99999999, 1))
    assert inexistente.status_code == 422
    assert inexistente.json()["erro"]["detalhes"][0]["regra"] == "opção inexistente"
    assert estoque_de(loja["dupla"]) == 2


def test_produto_desativado_nao_pode_ser_comprado(client, cliente, loja):
    from app.models import Produto
    with SessionLocal() as db:
        db.execute(update(Produto).where(Produto.id == loja["produto_id"]).values(ativo=False))
        db.commit()
    r = _fechar(client, cliente["h"], (loja["dupla"], 1))
    assert r.status_code == 409 and estoque_de(loja["dupla"]) == 2


def test_preco_do_pedido_antigo_nao_muda_quando_a_opcao_e_reajustada(client, cliente, loja):
    p = _fechar(client, cliente["h"], (loja["dupla"], 1)).json()
    with SessionLocal() as db:
        db.execute(update(Opcao).where(Opcao.id == loja["dupla"]).values(preco=Decimal("999.00")))
        db.commit()
    de_novo = client.get(f"/pedidos/{p['id']}", headers=cliente["h"]).json()
    assert Decimal(de_novo["itens"][0]["preco_unitario"]) == Decimal("200.00")
    assert Decimal(de_novo["valor_total"]) == Decimal("200.00")


# ----------------------------------------------------------- meus pedidos
def test_cliente_ve_so_os_proprios_pedidos(client, cliente, cliente2, loja):
    a = _fechar(client, cliente["h"], (loja["unica"], 1)).json()
    b = _fechar(client, cliente2["h"], (loja["dupla"], 1)).json()
    meus = client.get("/pedidos/meus", headers=cliente["h"]).json()
    assert [p["id"] for p in meus] == [a["id"]]
    assert meus[0]["itens"][0]["nome"].startswith("Peça de teste")
    assert client.get("/pedidos/meus").status_code == 401
    # pedido de outra pessoa responde como se não existisse
    assert client.get(f"/pedidos/{b['id']}", headers=cliente["h"]).status_code == 404
    assert client.get(f"/pedidos/{a['id']}", headers=cliente["h"]).status_code == 200


# --------------------------------------------------------- gestão (admin)
def test_rotas_de_admin_401_sem_token_e_403_para_cliente(client, cliente, admin, loja):
    p = _fechar(client, cliente["h"], (loja["dupla"], 1)).json()
    for chamada in (lambda h: client.get("/pedidos", headers=h),
                    lambda h: client.patch(f"/pedidos/{p['id']}/status", headers=h, json={"status": "pago"})):
        assert chamada({}).status_code == 401
        assert chamada(cliente["h"]).status_code == 403
    ok = client.get("/pedidos", headers=admin["h"], params={"status": "aguardando_pagamento"})
    assert ok.status_code == 200
    assert p["id"] in [x["id"] for x in ok.json()["itens"]]
    assert "cliente_email" in ok.json()["itens"][0]
    assert client.get(f"/pedidos/{p['id']}", headers=admin["h"]).status_code == 200  # admin vê qualquer um


def test_fluxo_de_status_ate_entregue_e_transicoes_invalidas(client, cliente, admin, loja):
    p = _fechar(client, cliente["h"], (loja["dupla"], 1)).json()
    url = f"/pedidos/{p['id']}/status"
    mudar = lambda s: client.patch(url, headers=admin["h"], json={"status": s})
    pulo = mudar("entregue")
    assert pulo.status_code == 409 and "só é possível ir para" in pulo.json()["erro"]["detalhes"][0]["como_corrigir"]
    for s in ("pago", "enviado", "entregue"):
        r = mudar(s)
        assert r.status_code == 200 and r.json()["status"] == s
    assert mudar("cancelado").status_code == 409  # já entregue: estado final
    assert mudar("pago").status_code == 409
    assert mudar("inventado").status_code == 422
    assert client.patch("/pedidos/99999999/status", headers=admin["h"], json={"status": "pago"}).status_code == 404


def test_cancelar_devolve_as_pecas_ao_estoque(client, cliente, admin, loja):
    p = _fechar(client, cliente["h"], (loja["unica"], 1), (loja["dupla"], 2)).json()
    assert estoque_de(loja["unica"]) == 0 and estoque_de(loja["dupla"]) == 0
    r = client.patch(f"/pedidos/{p['id']}/status", headers=admin["h"], json={"status": "cancelado"})
    assert r.status_code == 200 and r.json()["status"] == "cancelado"
    assert estoque_de(loja["unica"]) == 1 and estoque_de(loja["dupla"]) == 2
    # cancelar de novo não devolve estoque em dobro
    assert client.patch(f"/pedidos/{p['id']}/status", headers=admin["h"], json={"status": "cancelado"}).status_code == 409
    assert estoque_de(loja["unica"]) == 1


def test_nao_da_para_cancelar_depois_de_enviado(client, cliente, admin, loja):
    p = _fechar(client, cliente["h"], (loja["dupla"], 1)).json()
    url = f"/pedidos/{p['id']}/status"
    for s in ("pago", "enviado"):
        assert client.patch(url, headers=admin["h"], json={"status": s}).status_code == 200
    assert client.patch(url, headers=admin["h"], json={"status": "cancelado"}).status_code == 409
    assert estoque_de(loja["dupla"]) == 1  # não foi devolvido
