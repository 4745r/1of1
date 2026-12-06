# API — 1/1

Swagger interativo em `http://localhost:8000/docs` (esquema em `/openapi.json`).
Autenticação: `Authorization: Bearer <token>`, com o token vindo de `POST /auth/login`.

## Rotas desta etapa

| Método e rota | Acesso | Sucesso | Erros possíveis |
|---|---|---|---|
| `POST /auth/registro` | público | 201 | 409 e-mail já cadastrado · 422 dados inválidos · 400 JSON ilegível |
| `POST /auth/login` | público | 200 (JWT) | 401 e-mail ou senha incorretos · 422 |
| `GET /auth/eu` | logado | 200 | 401 token ausente, inválido ou expirado |
| `PATCH /auth/eu` | logado | 200 (nome e e-mail) | 409 e-mail já usado por outra conta · 422 · 401 |
| `POST /auth/eu/senha` | logado | 204 | 422 senha atual incorreta ou senha nova inválida · 401 |
| `GET /estilos` | público | 200 | — |
| `GET /tipos-peca` | público | 200 | — |
| `GET /produtos` | público | 200 | 422 parâmetro inválido |
| `GET /produtos/{id}` | público | 200 | 404 inexistente ou desativado · 422 id inválido |
| `POST /pedidos` | logado | 201 | 401 · 409 estoque insuficiente ou peça esgotada (nada gravado) · 422 sacola inválida |
| `GET /pedidos/meus` | logado | 200 | 401 |
| `GET /pedidos/{id}` | dono do pedido ou admin | 200 | 401 · 404 não existe ou é de outra pessoa |
| `GET /pedidos?status=&pagina=` | **admin** | 200 | 401 · 403 |
| `PATCH /pedidos/{id}/status` | **admin** | 200 | 401 · 403 · 404 · 409 transição não permitida · 422 status inválido |
| `GET /admin/estilos` · `GET /admin/tipos-peca` | **admin** | 200 | 401 · 403 |
| `POST /estilos` · `POST /tipos-peca` | **admin** | 201 | 401 · 403 · 409 nome já existe · 422 |
| `PUT /estilos/{id}` · `PUT /tipos-peca/{id}` | **admin** | 200 | 401 · 403 · 404 · 409 · 422 |
| `DELETE /estilos/{id}` · `DELETE /tipos-peca/{id}` | **admin** | 204 (desativa) | 401 · 403 · 404 |
| `GET /admin/produtos` | **admin** | 200 | 401 · 403 · 422 |
| `GET /admin/produtos/{id}` | **admin** | 200 | 401 · 403 · 404 |
| `POST /produtos` | **admin** | 201 | 401 · 403 · 422 preço ≤ 0, estoque < 0, referência inválida… |
| `PUT /produtos/{id}` | **admin** | 200 | 401 · 403 · 404 · 422 |
| `DELETE /produtos/{id}` | **admin** | 204 (desativa) | 401 · 403 · 404 |
| `POST /produtos/{id}/opcoes` | **admin** | 201 | 401 · 403 · 404 · 409 opção repetida · 422 |
| `PUT /opcoes/{id}` | **admin** | 200 | 401 · 403 · 404 · 422 |
| `DELETE /opcoes/{id}` | **admin** | 204 | 401 · 403 · 404 · 409 opção já vendida |
| `GET /saude` | público | 200 | — |

### `GET /produtos` — parâmetros

`busca` (parte do nome) · `tipo` (id) · `estilo` (id) · `condicao` (`novo`/`usado`) · `tamanho` · `ordem` (`recentes`, `menor_preco`, `maior_preco`) · `pagina` (≥ 1) · `tamanho_pagina` (1 a 48, padrão 12).

Regras do catálogo:
- só produtos **ativos** e com ao menos uma opção;
- peça **esgotada** continua na lista, mas sempre no final, qualquer que seja a ordenação;
- `condicao` e `tamanho` valem para a **mesma opção** e só contam opções com estoque;
- `preco_a_partir` é o menor preço entre as opções em estoque (se tudo esgotou, entre todas);
- `ultima_peca` é verdadeiro quando sobra 1 unidade somando todas as opções;
- `tamanhos_disponiveis` lista só os tamanhos com estoque, na ordem PP, P, M, G, GG…, depois números, depois ÚNICO.

Valores em dinheiro vêm como **texto decimal** (`"1250.00"`), para o JSON não perder precisão.

## Fechamento do pedido (`POST /pedidos`)

Corpo: `{"itens": [{"opcao_id": 3, "quantidade": 1}, ...]}`. Só ids e quantidades: **preço e total nunca vêm do cliente**.
Qualquer `preco`, `preco_unitario` ou `valor_total` enviado é ignorado.

Tudo acontece em **uma transação**:
1. as linhas das opções são travadas (`SELECT ... FOR UPDATE`, em ordem de id, para não dar deadlock);
2. se alguma peça estiver esgotada, desativada ou sem a quantidade pedida, a transação é desfeita e a resposta é **409** com uma entrada em `detalhes` para cada peça problemática (nome, tamanho, condição, quantidade pedida e disponível);
3. senão, o estoque é baixado, o pedido e os itens são gravados com `preco_unitario` = preço da opção **naquele momento** e `valor_total` calculado no servidor (`NUMERIC`, nunca float).

Como as linhas ficam travadas, duas pessoas disputando a mesma peça única nunca levam as duas: uma recebe 201 e a outra, 409.
O `CHECK (estoque >= 0)` do banco é a última defesa. (Teste automatizado: `test_peca_unica_disputada_por_dois_clientes_so_um_leva`.)

Erros do pedido: **422** para sacola vazia, item repetido, quantidade < 1 ou opção que não existe (o cliente montou a requisição errado); **409** para o que depende do estado da loja (a peça acabou). Pedido de outra pessoa responde **404**, para não revelar que existe.

## Status do pedido (admin)

| De | Para |
|---|---|
| aguardando_pagamento | pago · cancelado |
| pago | enviado · cancelado |
| enviado | entregue |
| entregue, cancelado | — (estados finais) |

Mudança fora dessa tabela devolve **409** dizendo para onde é possível ir. **Cancelar devolve as peças ao estoque** na mesma transação (e não dá para cancelar duas vezes, então o estoque não é devolvido em dobro). Depois de **enviado** não se cancela.

## CRUD do admin (categorias, produtos e opções)

- **Categorias** são duas tabelas, `estilos` e `tipos-peca`, com as mesmas rotas. O nome é único **sem diferenciar maiúsculas** (409 se repetir). `DELETE` só **desativa**: a categoria some das listas públicas e passa a aparecer com `ativo: false` em `/admin/...`. Para reativar, `PUT` com `ativo: true`. Não dá para colocar um produto novo numa categoria desativada (422).
- **Produto** (`POST /produtos`) é criado já com suas opções (ao menos uma). Validado na API **e** por CHECK no banco: `preco > 0` (até 2 casas) e `estoque >= 0`. A foto é uma URL http(s). `PUT /produtos/{id}` edita nome, marca, descrição, foto, tipo, estilos e `ativo`, sem mexer nas opções.
- **`DELETE /produtos/{id}` nunca apaga de verdade**: marca `ativo = false`. O produto sai do catálogo mas continua no banco e nos pedidos antigos; reativa com `PUT`.
- **Opções**: `POST /produtos/{id}/opcoes` acrescenta tamanho + condição (uma por combinação, 409 se repetir; o tamanho é gravado em maiúsculas). `PUT /opcoes/{id}` ajusta **preço e estoque** (estoque como valor absoluto, com a linha travada para não colidir com uma compra em andamento). Tamanho e condição não mudam, porque identificam a opção nos pedidos. `DELETE /opcoes/{id}` só apaga opção que **nunca foi vendida**; vendida devolve 409 (o banco também bloqueia, FK RESTRICT), e o caminho é zerar o estoque.
- Controle de estoque = `PUT /opcoes/{id}`; zerar tudo deixa o produto "esgotado" no catálogo.

## Formato único de erro

```json
{"erro": {"codigo": "validacao", "mensagem": "Os dados enviados são inválidos.",
          "detalhes": [{"campo": "senha", "regra": "String should have at least 8 characters"}]}}
```

| Status | Quando |
|---|---|
| 400 | corpo com JSON ilegível (erro de sintaxe) |
| 401 | não autenticado: token ausente, inválido ou expirado (a resposta traz `WWW-Authenticate: Bearer`) |
| 403 | autenticado, mas sem permissão (rota de admin com conta de cliente) |
| 404 | recurso ou rota inexistente |
| 409 | dado válido, mas o estado atual recusa (e-mail já cadastrado; estoque insuficiente; transição de status não permitida) |
| 422 | JSON legível que viola uma regra de validação |

## Decisões de segurança

- Senha guardada só como hash **bcrypt**; a API nunca devolve `senha_hash`.
- `JWT_SECRET` vem do ambiente e a API **não sobe** se faltar ou tiver menos de 32 caracteres.
- Quem se registra é **sempre cliente**: o campo `papel` enviado no corpo é ignorado.
- Login com e-mail inexistente e com senha errada devolve a **mesma mensagem** e gasta o mesmo tempo (um hash falso é verificado quando o e-mail não existe), para não revelar quais e-mails têm conta.
- O e-mail é normalizado (minúsculas) e o UNIQUE do banco decide corridas de registro simultâneo.
- Consultas sempre parametrizadas pelo ORM; os curingas `%` e `_` da busca são tratados como texto.
- CORS aceita **somente** a origem do front-end (`FRONTEND_ORIGIN`).

## Organização do código (`backend/app`)

`routers/` (HTTP, sem regra de negócio) → `services/` (regras) → `repositories/` (consultas) → `models.py`. `schemas/` tem os modelos Pydantic de entrada e saída, `errors.py` o tratamento central de erros e `security.py` o hash e o JWT.
