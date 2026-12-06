import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { dinheiro } from '../format'
import { useTituloDaPagina } from '../hooks'
import { Vazio } from '../components/Estados'

export default function Sacola() {
  useTituloDaPagina('Sacola')
  const { itens, quantidadeTotal, totalEstimado, definirQuantidade, remover, limpar, ajustarComConflitos } = useCart()
  const { usuario } = useAuth()
  const navigate = useNavigate()
  const [enviando, setEnviando] = useState(false)
  const [conflito, setConflito] = useState(null) // erro 409
  const [erro, setErro] = useState(null)

  async function finalizar() {
    if (!usuario) {
      navigate('/entrar?proximo=' + encodeURIComponent('/sacola'))
      return
    }
    setEnviando(true)
    setConflito(null)
    setErro(null)
    try {
      // Só ids e quantidades: o servidor calcula preço e total.
      const pedido = await api('/pedidos', {
        metodo: 'POST',
        corpo: { itens: itens.map((i) => ({ opcao_id: i.opcao_id, quantidade: i.quantidade })) },
      })
      limpar()
      navigate(`/pedido/${pedido.id}`)
    } catch (e) {
      if (e.status === 409) setConflito(e)
      else setErro(e)
    } finally {
      setEnviando(false)
    }
  }

  if (itens.length === 0 && !conflito) {
    return (
      <div className="pagina">
        <h1 className="titulo-pagina">SACOLA</h1>
        <Vazio texto="SUA SACOLA ESTÁ VAZIA.">
          <Link className="botao botao--contorno" to="/shop">
            IR PARA O SHOP
          </Link>
        </Vazio>
      </div>
    )
  }

  return (
    <div className="pagina">
      <h1 className="titulo-pagina">SACOLA</h1>

      {conflito && (
        <div className="alerta" role="alert">
          <p className="alerta__titulo">{conflito.message}</p>
          <ul>
            {conflito.detalhes.map((d) => (
              <li key={d.opcao_id}>
                <strong>{d.peca}</strong>: {d.regra}
                {d.regra !== 'peça esgotada' && ` (pedido ${d.pedido}, disponível ${d.disponivel})`}
              </li>
            ))}
          </ul>
          <button
            type="button"
            className="botao"
            onClick={() => {
              ajustarComConflitos(conflito.detalhes)
              setConflito(null)
            }}
          >
            AJUSTAR SACOLA
          </button>
        </div>
      )}
      {erro && (
        <div className="alerta" role="alert">
          <p className="alerta__titulo">{erro.message}</p>
          {erro.status === 422 && (
            <button type="button" className="botao botao--contorno" onClick={() => { limpar(); setErro(null) }}>
              ESVAZIAR SACOLA
            </button>
          )}
        </div>
      )}

      <div className="sacola">
        <ul className="lista-itens">
          {itens.map((i) => (
            <li key={i.opcao_id} className="item">
              <Link to={`/produto/${i.produto_id}`} className="item__foto">
                {i.imagem_url ? <img src={i.imagem_url} alt={`${i.nome}, ${i.marca}`} /> : <span className="card__sem-foto">SEM FOTO</span>}
              </Link>
              <div className="item__info">
                <p className="card__marca">{i.marca}</p>
                <p className="item__nome">{i.nome}</p>
                <p className="item__meta">
                  {i.tamanho} · {i.condicao.toUpperCase()}
                </p>
                {i.estoque > 1 && (
                  <div className="quantidade" role="group" aria-label={`Quantidade de ${i.nome}`}>
                    <button type="button" aria-label="Diminuir quantidade" disabled={i.quantidade <= 1} onClick={() => definirQuantidade(i.opcao_id, i.quantidade - 1)}>
                      −
                    </button>
                    <span aria-live="polite">{i.quantidade}</span>
                    <button type="button" aria-label="Aumentar quantidade" disabled={i.quantidade >= i.estoque} onClick={() => definirQuantidade(i.opcao_id, i.quantidade + 1)}>
                      +
                    </button>
                  </div>
                )}
                <button type="button" className="botao-texto" onClick={() => remover(i.opcao_id)} aria-label={`Remover ${i.nome} da sacola`}>
                  REMOVER
                </button>
              </div>
              <div className="item__preco">
                <p>{dinheiro(Number(i.preco) * i.quantidade)}</p>
                {i.quantidade > 1 && <p className="campo__ajuda">{i.quantidade} × {dinheiro(i.preco)}</p>}
              </div>
            </li>
          ))}
        </ul>
        <aside className="resumo" aria-label="Resumo do pedido">
          <p className="resumo__total">
            <span>
              TOTAL · {quantidadeTotal} {quantidadeTotal === 1 ? 'PEÇA' : 'PEÇAS'}
            </span>
            <strong>{dinheiro(totalEstimado)}</strong>
          </p>
          <p className="campo__ajuda">O valor final é calculado pela loja ao finalizar.</p>
          <button type="button" className="botao botao--largo" onClick={finalizar} disabled={enviando || itens.length === 0}>
            {enviando ? 'FINALIZANDO…' : 'FINALIZAR PEDIDO'}
          </button>
          {!usuario && <p className="campo__ajuda">Você vai entrar na sua conta antes de finalizar.</p>}
        </aside>
      </div>
    </div>
  )
}
