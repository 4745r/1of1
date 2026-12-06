# 1/1 — Loja de revenda de roupas

Aplicação web full-stack da AV5 de Desenvolvimento Web (Unochapecó).
Stack: PostgreSQL + Alembic · FastAPI + SQLAlchemy + Pydantic · React (Vite) · Docker Compose.

**Estado atual:** banco, API e front-end prontos. Visitante (catálogo, busca, filtros, detalhe), cliente (sacola, pedido, meus pedidos, perfil) e administrador (produtos, opções e estoque, categorias, pedidos).

## Como subir tudo do zero

```bash
cp .env.example .env      # depois edite o .env e troque as senhas
docker compose up --build
```

Antes, no `.env`, troque as senhas e defina o `JWT_SECRET` (a API não sobe com o valor de exemplo).

O serviço `migrate` aplica as migrations (`alembic upgrade head`) e roda o seed:
1 administrador (e-mail e senha vêm do `.env`), 3 estilos, 3 tipos de peça e 15 produtos com 28 opções.
As 4 últimas peças do seed (Cardigan Red Heart, Bota Tabi, Óculos de sol e Chinelo Nike Victori One) têm foto real, em `frontend/public/produtos/`; as outras usam imagem de exemplo.
No admin, o campo de foto aceita uma URL (`https://...`) ou um caminho do próprio site (`/produtos/arquivo.jpg`).
Depois sobe a API em `http://localhost:8000` (Swagger em `/docs`) e o front-end em `http://localhost:5173`.
O login do administrador é o `ADMIN_EMAIL` / `ADMIN_PASSWORD` do `.env`.

Nenhuma senha ou chave fica no código: tudo vem de variáveis de ambiente (`.env`, que não vai para o Git).

## Rodar sem Docker (opcional, para desenvolvimento)

```bash
cd backend
pip install -r requirements-dev.txt
# no .env: POSTGRES_HOST=localhost
alembic upgrade head
python -m scripts.seed
python -m scripts.verifica_restricoes   # tenta quebrar as regras do banco
alembic check                           # confirma que modelos e banco batem
pytest                                  # testes da API contra o PostgreSQL real
uvicorn app.main:app --reload           # sobe a API em http://localhost:8000
```

Front-end (outro terminal):

```bash
cd frontend
cp .env.example .env     # VITE_API_URL=http://localhost:8000
npm install
npm run dev              # http://localhost:5173
```

O carrinho (sacola) fica no navegador (`localStorage`): o servidor recalcula preços e confere o estoque no fechamento do pedido.

## Documentação

- `docs/modelagem.md` — modelo conceitual, DER, restrições, índices e justificativas.
- `docs/api.md` — rotas, formato de erro, regras do catálogo e decisões de segurança.
- `docs/declaracao-uso-ia.md` — declaração de uso de IA (Resolução 002/CONSUN/2026).
