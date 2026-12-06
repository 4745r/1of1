"""Carga inicial (seed) da loja 1/1.

Cria: 1 administrador (credenciais vindas do ambiente, nunca do código),
3 estilos, 3 tipos de peça e 15 produtos com suas opções.

É idempotente: pode rodar mais de uma vez sem duplicar nada.
Uso:  python -m scripts.seed
"""
import sys
from decimal import Decimal
from urllib.parse import quote

import bcrypt
from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import Estilo, Opcao, Produto, TipoPeca, Usuario

ESTILOS = ["High Fashion", "Streetwear", "Esportivo"]
TIPOS = ["Calçados", "Vestuário", "Acessórios"]

# (nome, marca, tipo, [estilos], descrição, [(tamanho, condição, preço, estoque)])
# Marcas fictícias nas peças de exemplo; as 4 últimas usam marcas e fotos reais. Estoque 1 = peça única; estoque 0 = esgotado.
PRODUTOS = [
    ("Jaqueta corta-vento", "VELA", "Vestuário", ["Streetwear", "Esportivo"],
     "Jaqueta leve com capuz embutido.",
     [("M", "usado", "1250.00", 1), ("G", "novo", "1490.00", 3)]),
    ("Camiseta estampada", "RUA 7", "Vestuário", ["Streetwear"],
     "Algodão pesado, estampa frontal.",
     [("P", "novo", "390.00", 5), ("M", "novo", "390.00", 5), ("G", "usado", "290.00", 1)]),
    ("Tênis de corrida", "ONZE", "Calçados", ["Esportivo"],
     "Amortecimento reativo, solado de borracha.",
     [("42", "usado", "890.00", 1), ("43", "novo", "1190.00", 2)]),
    ("Moletom com capuz", "RUA 7", "Vestuário", ["Streetwear"],
     "Moletom felpado com bolso canguru.",
     [("M", "novo", "540.00", 4), ("G", "novo", "540.00", 3), ("GG", "usado", "380.00", 1)]),
    ("Boné trucker", "SUL STUDIO", "Acessórios", ["Streetwear"],
     "Boné com tela traseira e ajuste.", [("ÚNICO", "novo", "320.00", 6)]),
    ("Calça cargo", "VELA", "Vestuário", ["Streetwear", "Esportivo"],
     "Calça com bolsos laterais.",
     [("38", "usado", "480.00", 1), ("40", "novo", "650.00", 2)]),
    ("Bolsa tiracolo", "ATELIER NORTE", "Acessórios", ["High Fashion"],
     "Bolsa pequena de couro.", [("ÚNICO", "usado", "760.00", 0)]),
    ("Blazer de alfaiataria", "ATELIER NORTE", "Vestuário", ["High Fashion"],
     "Corte reto, lã fria.",
     [("48", "usado", "1890.00", 1), ("50", "novo", "3200.00", 1)]),
    ("Tênis cano alto", "MONOLITO", "Calçados", ["Streetwear"],
     "Cano alto, cadarço grosso.",
     [("41", "novo", "1290.00", 2), ("42", "usado", "780.00", 1)]),
    ("Camisa oversized", "ATELIER NORTE", "Vestuário", ["High Fashion"],
     "Camisa ampla de algodão.",
     [("M", "novo", "980.00", 2), ("G", "novo", "980.00", 2)]),
    ("Meião esportivo", "ONZE", "Acessórios", ["Esportivo"],
     "Par de meiões de compressão leve.", [("ÚNICO", "novo", "90.00", 12)]),
    # --- Peças com foto real (arquivos em frontend/public/produtos/) ---
    # O catálogo mostra os mais recentes primeiro (criado_em, depois id decrescente),
    # então a ORDEM AQUI É INVERTIDA: a última da lista aparece primeiro na loja.
    ("Chinelo Nike Victori One", "NIKE", "Calçados", ["Esportivo", "Streetwear"],
     "Chinelo slide preto com tira larga e logo em branco.",
     [("40", "novo", "220.00", 5), ("42", "novo", "220.00", 5)]),
    ("Óculos de sol", "RAY-BAN", "Acessórios", ["High Fashion", "Streetwear"],
     "Armação preta fosca, lentes escuras.",
     [("ÚNICO", "usado", "450.00", 1), ("ÚNICO", "novo", "790.00", 3)]),
    ("Bota Tabi", "MAISON MARGIELA", "Calçados", ["High Fashion", "Streetwear"],
     "Bota chelsea de couro preto brilhante, solado grosso.", [("39", "usado", "2890.00", 1)]),
    ("Cardigan Red Heart", "COMME DES GARÇONS", "Vestuário", ["High Fashion", "Streetwear"],
     "Cardigan de lã preto com patch de coração vermelho.",
     [("M", "usado", "1450.00", 1), ("G", "usado", "1450.00", 1)]),
]


# Fotos reais já no projeto; as demais peças usam imagem de exemplo.
FOTOS = {
    "Chinelo Nike Victori One": "/produtos/chinelo-nike-victori-one.jpg",
    "Óculos de sol": "/produtos/oculos-de-sol.jpg",
    "Bota Tabi": "/produtos/bota-tabi.jpg",
    "Cardigan Red Heart": "/produtos/cardigan-red-heart.jpg",
}


def imagem_placeholder(nome: str) -> str:
    # Imagem de exemplo (URL) para as peças que ainda não têm foto real.
    return f"https://placehold.co/600x750?text={quote(nome)}"


def criar_admin(db) -> None:
    if not settings.admin_email or not settings.admin_password:
        sys.exit("Defina ADMIN_EMAIL e ADMIN_PASSWORD no .env antes de rodar o seed.")
    existente = db.scalar(select(Usuario).where(Usuario.email == settings.admin_email))
    if existente:
        print(f"Admin já existe: {settings.admin_email}")
        return
    senha_hash = bcrypt.hashpw(
        settings.admin_password.encode(), bcrypt.gensalt()
    ).decode()
    db.add(
        Usuario(
            nome=settings.admin_nome,
            email=settings.admin_email,
            senha_hash=senha_hash,
            papel="admin",
        )
    )
    print(f"Admin criado: {settings.admin_email}")


def obter_ou_criar(db, modelo, nome: str):
    obj = db.scalar(select(modelo).where(modelo.nome == nome))
    if obj is None:
        obj = modelo(nome=nome)
        db.add(obj)
        db.flush()
    return obj


def main() -> None:
    with SessionLocal() as db:
        criar_admin(db)

        estilos = {nome: obter_ou_criar(db, Estilo, nome) for nome in ESTILOS}
        tipos = {nome: obter_ou_criar(db, TipoPeca, nome) for nome in TIPOS}

        novos = 0
        for nome, marca, tipo, estilos_do_produto, descricao, opcoes in PRODUTOS:
            if db.scalar(select(Produto).where(Produto.nome == nome, Produto.marca == marca)):
                continue
            produto = Produto(
                nome=nome,
                marca=marca,
                descricao=descricao,
                imagem_url=FOTOS.get(nome) or imagem_placeholder(nome),
                tipo_peca=tipos[tipo],
                estilos=[estilos[e] for e in estilos_do_produto],
                opcoes=[
                    Opcao(tamanho=t, condicao=c, preco=Decimal(p), estoque=e)
                    for t, c, p, e in opcoes
                ],
            )
            db.add(produto)
            novos += 1

        db.commit()
        print(f"Seed concluído: {novos} produto(s) novo(s).")


if __name__ == "__main__":
    main()
