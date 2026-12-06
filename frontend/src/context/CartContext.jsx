import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

// O carrinho vive só no front-end (localStorage). O servidor nunca confia nele:
// ao fechar o pedido, preço, total e estoque são recalculados e conferidos lá.
const CHAVE = '1of1:sacola'
const CartContext = createContext(null)

function ler() {
  try {
    const dados = JSON.parse(localStorage.getItem(CHAVE) || '[]')
    return Array.isArray(dados) ? dados : []
  } catch {
    return []
  }
}

export function CartProvider({ children }) {
  const [itens, setItens] = useState(ler)

  useEffect(() => {
    localStorage.setItem(CHAVE, JSON.stringify(itens))
  }, [itens])

  // item: { opcao_id, produto_id, nome, marca, imagem_url, tamanho, condicao, preco, estoque }
  const adicionar = useCallback((item) => {
    setItens((atual) => {
      const existente = atual.find((i) => i.opcao_id === item.opcao_id)
      if (!existente) return [...atual, { ...item, quantidade: 1 }]
      return atual.map((i) =>
        i.opcao_id === item.opcao_id
          ? { ...i, estoque: item.estoque, preco: item.preco, quantidade: Math.min(i.quantidade + 1, item.estoque) }
          : i,
      )
    })
  }, [])

  const definirQuantidade = useCallback((opcaoId, quantidade) => {
    setItens((atual) =>
      atual.map((i) => (i.opcao_id === opcaoId ? { ...i, quantidade: Math.max(1, Math.min(quantidade, i.estoque)) } : i)),
    )
  }, [])

  const remover = useCallback((opcaoId) => setItens((atual) => atual.filter((i) => i.opcao_id !== opcaoId)), [])
  const limpar = useCallback(() => setItens([]), [])

  // Aplica o que a API disse num 409: tira o que esgotou e reduz o que passou do estoque.
  const ajustarComConflitos = useCallback((detalhes) => {
    setItens((atual) =>
      atual
        .map((i) => {
          const c = detalhes.find((d) => d.opcao_id === i.opcao_id)
          if (!c) return i
          if (c.disponivel <= 0) return null
          return { ...i, estoque: c.disponivel, quantidade: Math.min(i.quantidade, c.disponivel) }
        })
        .filter(Boolean),
    )
  }, [])

  const valor = useMemo(() => {
    const quantidadeTotal = itens.reduce((s, i) => s + i.quantidade, 0)
    // Só para mostrar na tela: o total que vale é o calculado no servidor.
    const totalEstimado = itens.reduce((s, i) => s + Number(i.preco) * i.quantidade, 0)
    return { itens, quantidadeTotal, totalEstimado, adicionar, definirQuantidade, remover, limpar, ajustarComConflitos }
  }, [itens, adicionar, definirQuantidade, remover, limpar, ajustarComConflitos])

  return <CartContext.Provider value={valor}>{children}</CartContext.Provider>
}

export const useCart = () => useContext(CartContext)
