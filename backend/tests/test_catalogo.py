from decimal import Decimal

from sqlalchemy import update

from app.database import SessionLocal
from app.models import Produto


def _lista(client, **params):
    r = client.get("/produtos", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_catalogo_lista_os_15_produtos_ativos_do_seed(client):
    dados = _lista(client, tamanho_pagina=48)
    assert dados["total"] == 15
    assert len(dados["itens"]) == 15


def test_esgotados_ficam_por_ultimo(client):
    itens = _lista(client, tamanho_pagina=48)["itens"]
    flags = [i["esgotado"] for i in itens]
    assert flags == sorted(flags)  # False ... False, True ... True
    assert itens[-1]["nome"] == "Bolsa tiracolo"


def test_card_traz_preco_a_partir_tamanhos_e_selo(client):
    tabi = _lista(client, busca="tabi")["itens"][0]
    assert tabi["preco_a_partir"] == "2890.00"
    assert tabi["tamanhos_disponiveis"] == ["39"]
    assert tabi["ultima_peca"] is True and tabi["esgotado"] is False
    assert [e["nome"] for e in tabi["estilos"]] == ["High Fashion", "Streetwear"]


def test_busca_por_nome_ignora_maiusculas_e_trata_curingas_como_texto(client):
    assert _lista(client, busca="JAQUETA")["total"] == 1
    assert _lista(client, busca="%")["total"] == 0  # '%' é texto, não curinga


def test_filtro_por_tipo_e_por_estilo(client):
    tipos = {t["nome"]: t["id"] for t in client.get("/tipos-peca").json()}
    estilos = {e["nome"]: e["id"] for e in client.get("/estilos").json()}
    calcados = _lista(client, tipo=tipos["Calçados"], tamanho_pagina=48)
    assert calcados["total"] == 4 and all(i["tipo_peca"]["nome"] == "Calçados" for i in calcados["itens"])
    esportivo = _lista(client, estilo=estilos["Esportivo"], tamanho_pagina=48)
    assert esportivo["total"] > 0
    assert all("Esportivo" in [e["nome"] for e in i["estilos"]] for i in esportivo["itens"])


def test_filtro_de_condicao_e_tamanho_vale_para_a_mesma_opcao_em_estoque(client):
    usados_m = _lista(client, condicao="usado", tamanho="M", tamanho_pagina=48)["itens"]
    nomes = {i["nome"] for i in usados_m}
    assert "Jaqueta corta-vento" in nomes and "Cardigan Red Heart" in nomes
    # Bolsa tiracolo é usada, mas está esgotada: não aparece em filtro de condição.
    assert "Bolsa tiracolo" not in {i["nome"] for i in _lista(client, condicao="usado", tamanho_pagina=48)["itens"]}


def test_ordenacao_por_preco_mantem_esgotados_no_fim(client):
    menor = _lista(client, ordem="menor_preco", tamanho_pagina=48)["itens"]
    disponiveis = [Decimal(i["preco_a_partir"]) for i in menor if not i["esgotado"]]
    assert disponiveis == sorted(disponiveis)
    assert menor[-1]["esgotado"] is True
    maior = _lista(client, ordem="maior_preco", tamanho_pagina=48)["itens"]
    caros = [Decimal(i["preco_a_partir"]) for i in maior if not i["esgotado"]]
    assert caros == sorted(caros, reverse=True)


def test_paginacao(client):
    p1 = _lista(client, tamanho_pagina=6, pagina=1)
    assert p1["total"] == 15 and p1["paginas"] == 3 and len(p1["itens"]) == 6
    p3 = _lista(client, tamanho_pagina=6, pagina=3)
    assert len(p3["itens"]) == 3
    ids = {i["id"] for i in p1["itens"]} | {i["id"] for i in _lista(client, tamanho_pagina=6, pagina=2)["itens"]} | {i["id"] for i in p3["itens"]}
    assert len(ids) == 15  # sem repetir nem perder item entre páginas
    assert _lista(client, tamanho_pagina=6, pagina=9)["itens"] == []


def test_parametros_invalidos_devolvem_422(client):
    for params in ({"pagina": 0}, {"tamanho_pagina": 500}, {"ordem": "aleatoria"}, {"condicao": "seminovo"}):
        r = client.get("/produtos", params=params)
        assert r.status_code == 422, params
        assert r.json()["erro"]["detalhes"]


def test_detalhe_traz_todas_as_opcoes_inclusive_sem_estoque(client):
    bolsa = _lista(client, busca="bolsa")["itens"][0]
    r = client.get(f"/produtos/{bolsa['id']}")
    assert r.status_code == 200
    d = r.json()
    assert d["esgotado"] is True and d["tamanhos_disponiveis"] == []
    assert d["opcoes"][0]["estoque"] == 0
    camiseta = _lista(client, busca="camiseta")["itens"][0]
    opcoes = client.get(f"/produtos/{camiseta['id']}").json()["opcoes"]
    assert [o["tamanho"] for o in opcoes] == ["P", "M", "G"]  # ordem de vestuário


def test_detalhe_inexistente_e_desativado_devolvem_404(client, produto_ativo_id):
    r = client.get("/produtos/999999")
    assert r.status_code == 404 and r.json()["erro"]["codigo"] == "nao_encontrado"
    assert client.get("/produtos/abc").status_code == 422
    with SessionLocal() as db:
        db.execute(update(Produto).where(Produto.id == produto_ativo_id).values(ativo=False))
        db.commit()
    try:
        assert client.get(f"/produtos/{produto_ativo_id}").status_code == 404
        assert _lista(client, tamanho_pagina=48)["total"] == 14  # sai do catálogo
    finally:
        with SessionLocal() as db:
            db.execute(update(Produto).where(Produto.id == produto_ativo_id).values(ativo=True))
            db.commit()


def test_cors_so_para_a_origem_do_front(client):
    ok = client.get("/estilos", headers={"Origin": "http://localhost:5173"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    outra = client.get("/estilos", headers={"Origin": "http://site-malicioso.com"})
    assert "access-control-allow-origin" not in outra.headers


def test_rota_inexistente_usa_o_formato_padrao_de_erro(client):
    r = client.get("/nao-existe")
    assert r.status_code == 404 and r.json()["erro"]["codigo"] == "nao_encontrado"


def test_swagger_e_openapi_acessiveis(client):
    assert client.get("/docs").status_code == 200
    esquema = client.get("/openapi.json").json()
    assert "/auth/registro" in esquema["paths"] and "/produtos" in esquema["paths"]
