# Modelagem do banco de dados — 1/1

Banco: PostgreSQL 16. Criado **somente por migrations do Alembic** (`backend/alembic/versions/0001_schema_inicial.py`).

## 1. Modelo conceitual (entidades e relacionamentos)

| Relacionamento | Cardinalidade | Observação |
|---|---|---|
| usuário **faz** pedido | 1:N | um usuário tem vários pedidos |
| pedido **contém** item | 1:N | item_pedido é a tabela mestre-detalhe |
| item **refere-se a** opção | N:1 | o item aponta para a opção (tamanho + condição), não para o card |
| produto **tem** opções | 1:N | cada combinação de tamanho e condição é uma opção, com preço e estoque próprios |
| produto **é de um** tipo de peça | N:1 | cada card tem um único tipo |
| produto **tem** estilos | N:N | resolvido pela tabela `produto_estilo` |

## 2. Modelo lógico (DER)

```mermaid
erDiagram
    USUARIO ||--o{ PEDIDO : faz
    PEDIDO ||--|{ ITEM_PEDIDO : contem
    OPCAO ||--o{ ITEM_PEDIDO : "e comprada em"
    PRODUTO ||--|{ OPCAO : tem
    TIPO_PECA ||--o{ PRODUTO : classifica
    PRODUTO ||--o{ PRODUTO_ESTILO : ""
    ESTILO ||--o{ PRODUTO_ESTILO : ""

    USUARIO {
        int id PK
        varchar nome
        varchar email UK
        varchar senha_hash
        varchar papel "cliente | admin"
        timestamptz criado_em
    }
    ESTILO {
        int id PK
        varchar nome UK
        bool ativo
    }
    TIPO_PECA {
        int id PK
        varchar nome UK
        bool ativo
    }
    PRODUTO {
        int id PK
        varchar nome "indice"
        varchar marca
        text descricao
        varchar imagem_url
        bool ativo "soft delete"
        int tipo_peca_id FK "indice"
        timestamptz criado_em
    }
    PRODUTO_ESTILO {
        int produto_id PK,FK
        int estilo_id PK,FK
    }
    OPCAO {
        int id PK
        int produto_id FK
        varchar tamanho
        varchar condicao "novo | usado"
        numeric preco "NUMERIC(10,2), > 0"
        int estoque ">= 0"
    }
    PEDIDO {
        int id PK
        int usuario_id FK "indice"
        varchar status
        numeric valor_total "NUMERIC(10,2)"
        timestamptz criado_em
    }
    ITEM_PEDIDO {
        int id PK
        int pedido_id FK
        int opcao_id FK
        int quantidade "> 0"
        numeric preco_unitario "preco na hora da compra"
    }
```

Status do pedido: `aguardando_pagamento`, `pago`, `enviado`, `entregue`, `cancelado`.

## 3. Restrições no próprio banco

| Regra | Onde |
|---|---|
| e-mail único | `uq_usuario_email` |
| nome único de estilo e de tipo de peça | `uq_estilo_nome`, `uq_tipo_peca_nome` |
| papel só `cliente` ou `admin` | `ck_usuario_papel_valido` |
| `preco > 0` | `ck_opcao_preco_positivo`, `ck_item_pedido_preco_unitario_positivo` |
| `estoque >= 0` | `ck_opcao_estoque_nao_negativo` |
| `quantidade > 0` | `ck_item_pedido_quantidade_positiva` |
| condição só `novo` ou `usado` | `ck_opcao_condicao_valida` |
| status do pedido só os cinco combinados | `ck_pedido_status_valido` |
| uma opção por (produto, tamanho, condição) | `uq_opcao_produto_id_tamanho_condicao` |
| um item por opção em cada pedido | `uq_item_pedido_pedido_id_opcao_id` |

### Ação de exclusão das chaves estrangeiras

| Chave estrangeira | Ação | Por quê |
|---|---|---|
| produto → tipo_peca | RESTRICT | não se apaga um tipo que está em uso |
| produto_estilo → produto | CASCADE | é só uma ligação |
| produto_estilo → estilo | RESTRICT | não se apaga um estilo que está em uso |
| opcao → produto | CASCADE | opção não existe sem o produto |
| pedido → usuario | RESTRICT | o histórico de pedidos não pode sumir |
| item_pedido → pedido | CASCADE | item não existe sem o pedido |
| item_pedido → opcao | RESTRICT | **protege o histórico**: opção vendida não pode ser apagada |

Efeito combinado: um produto **sem** pedidos pode ser apagado (as opções vão junto), mas um produto **com** pedidos é bloqueado pelo banco, porque `item_pedido → opcao` é RESTRICT. Por isso a API desativa o produto (`ativo = false`) em vez de apagar (soft delete).

### Índices

`produto(nome)` e `produto(tipo_peca_id)` para busca e filtro do catálogo; `produto_estilo(estilo_id)` para o filtro por estilo; `pedido(usuario_id)` para "meus pedidos"; `item_pedido(opcao_id)` para as chaves estrangeiras.
Limitação conhecida: um índice comum acelera busca por igualdade e por prefixo. Uma busca "contém" (`ILIKE '%texto%'`) não o usa; se o catálogo crescer, o caminho é o `pg_trgm` com índice GIN.

## 4. Justificativas (perguntas de arguição)

**Por que `NUMERIC(10,2)` e não `FLOAT` para dinheiro?**
`FLOAT` guarda números em binário e não representa exatamente a maioria dos decimais (em ponto flutuante, `0.1 + 0.2` dá `0.30000000000000004`). Em dinheiro, esse erro se acumula em somas e totais. `NUMERIC(10,2)` é decimal exato, com 2 casas, e vai até 99.999.999,99.

**Por que `item_pedido.preco_unitario`?**
O preço da opção pode mudar depois da compra. Gravar o preço no item faz o pedido antigo continuar mostrando o valor que o cliente de fato pagou. (Verificado: reajustar o preço da opção não altera o item já gravado.)

**Por que o carrinho fica no front-end e não no banco?**
O carrinho é temporário e pertence a uma sessão de navegação; guardá-lo no banco exigiria mais uma tabela e rotas só para isso. A regra que importa não depende dele: ao fechar o pedido, o servidor recalcula preço e total e confere o estoque dentro da transação, e responde 409 se uma peça acabou. Como muitas peças são únicas, o carrinho do front-end nunca "reserva" a peça, e quem finaliza primeiro leva.

**Por que `estilo` e `tipo_peca` em vez de uma tabela `categoria`?**
A AV5 pede categorias. Na 1/1 há duas classificações independentes: cada peça tem **um** tipo (calçado, vestuário, acessório) e **vários** estilos (a mesma bota pode ser high fashion e streetwear). Uma única tabela `categoria` misturaria as duas ideias e não permitiria o N:N. O CRUD de categorias (RF03) vale para as duas tabelas.

**Por que `opcao` é separada de `produto`?**
O card representa o modelo da peça; tamanho e condição mudam preço e estoque. Separar evita repetir marca, nome, descrição e foto em cada variação e permite que uma mesma peça exista como novo (várias unidades) e usado (peça única) ao mesmo tempo.

**Por que `CHECK` com texto em vez de `ENUM` do PostgreSQL?**
Mudar a lista de valores de um `ENUM` exige uma migration mais trabalhosa. Com `CHECK`, trocar a lista é só trocar a restrição.
