"""Verifica, no PostgreSQL de verdade, que as regras do banco bloqueiam dados inválidos.

Pré-requisito: migrations aplicadas e seed rodado.
Uso:  python -m scripts.verifica_restricoes
Tudo roda dentro de uma transação que é desfeita no final (nada fica gravado).
"""
from decimal import Decimal
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError
from app.database import engine

def tenta(conn, titulo, sql, params=None, deve_falhar=True):
    sp = conn.begin_nested()
    try:
        conn.execute(text(sql), params or {})
        sp.rollback()
        ok = not deve_falhar
        print(("OK  " if ok else "FALHOU ") + titulo + (" (aceitou)" if not deve_falhar else " (NÃO bloqueou!)"))
    except (IntegrityError, DataError) as e:
        sp.rollback()
        nome = getattr(getattr(e.orig, "diag", None), "constraint_name", None)
        print(("OK  " if deve_falhar else "FALHOU ") + titulo + f" -> bloqueado por {nome}")

with engine.connect() as conn:
    trans = conn.begin()
    uid = conn.execute(text("select id from usuario limit 1")).scalar()
    op_id, prod_id = conn.execute(text("select id, produto_id from opcao where estoque>0 limit 1")).one()
    ped = conn.execute(text("insert into pedido (usuario_id, valor_total) values (:u, 100) returning id"), {"u": uid}).scalar()
    conn.execute(text("insert into item_pedido (pedido_id, opcao_id, quantidade, preco_unitario) values (:p,:o,1,100)"), {"p": ped, "o": op_id})

    tenta(conn, "preco = 0", "insert into opcao (produto_id,tamanho,condicao,preco,estoque) values (:p,'XX','novo',0,1)", {"p": prod_id})
    tenta(conn, "preco negativo", "insert into opcao (produto_id,tamanho,condicao,preco,estoque) values (:p,'XX','novo',-5,1)", {"p": prod_id})
    tenta(conn, "estoque = -1", "insert into opcao (produto_id,tamanho,condicao,preco,estoque) values (:p,'XX','novo',10,-1)", {"p": prod_id})
    tenta(conn, "condição inválida", "insert into opcao (produto_id,tamanho,condicao,preco,estoque) values (:p,'XX','velho',10,1)", {"p": prod_id})
    tenta(conn, "opção duplicada (produto, tamanho, condição)", "insert into opcao (produto_id,tamanho,condicao,preco,estoque) select produto_id,tamanho,condicao,preco,estoque from opcao where id=:o", {"o": op_id})
    tenta(conn, "quantidade = 0", "insert into item_pedido (pedido_id,opcao_id,quantidade,preco_unitario) select :p, id, 0, 10 from opcao where id<>:o limit 1", {"p": ped, "o": op_id})
    tenta(conn, "preço unitário = 0", "insert into item_pedido (pedido_id,opcao_id,quantidade,preco_unitario) select :p, id, 1, 0 from opcao where id<>:o limit 1", {"p": ped, "o": op_id})
    tenta(conn, "mesma opção duas vezes no pedido", "insert into item_pedido (pedido_id,opcao_id,quantidade,preco_unitario) values (:p,:o,1,100)", {"p": ped, "o": op_id})
    tenta(conn, "papel inválido", "insert into usuario (nome,email,senha_hash,papel) values ('x','x@x.com','h','root')")
    tenta(conn, "e-mail repetido", "insert into usuario (nome,email,senha_hash) select 'x', email, 'h' from usuario limit 1")
    tenta(conn, "status de pedido inválido", "insert into pedido (usuario_id,status,valor_total) values (:u,'devolvido',10)", {"u": uid})
    tenta(conn, "valor_total negativo", "insert into pedido (usuario_id,valor_total) values (:u,-1)", {"u": uid})
    tenta(conn, "tipo de peça inexistente", "insert into produto (nome,marca,tipo_peca_id) values ('x','y',99999)")
    tenta(conn, "apagar produto que tem pedido (soft delete)", "delete from produto where id=:p", {"p": prod_id})
    tenta(conn, "apagar opção que tem pedido", "delete from opcao where id=:o", {"o": op_id})
    tenta(conn, "apagar usuário que tem pedido", "delete from usuario where id=:u", {"u": uid})
    tenta(conn, "apagar tipo de peça em uso", "delete from tipo_peca where id=(select tipo_peca_id from produto limit 1)")
    # caminhos felizes
    tenta(conn, "apagar produto SEM pedido (apaga as opções junto)", "delete from produto where id=(select p.id from produto p where not exists (select 1 from opcao o join item_pedido i on i.opcao_id=o.id where o.produto_id=p.id) limit 1)", deve_falhar=False)
    tenta(conn, "pedido válido com preço 129.90", "insert into pedido (usuario_id,valor_total) values (:u,129.90)", {"u": uid}, deve_falhar=False)

    # preço gravado no pedido não muda quando o preço da opção muda
    conn.execute(text("update opcao set preco = preco + 500 where id=:o"), {"o": op_id})
    pu = conn.execute(text("select preco_unitario from item_pedido where pedido_id=:p"), {"p": ped}).scalar()
    print(f"OK  preço do pedido antigo continua {pu} depois de reajustar a opção" if pu == Decimal("100.00") else "FALHOU preço mudou")
    # NUMERIC exato
    soma = conn.execute(text("select 0.1::numeric(10,2) + 0.2::numeric(10,2)")).scalar()
    print(f"OK  NUMERIC(10,2): 0.10 + 0.20 = {soma}")
    trans.rollback()
