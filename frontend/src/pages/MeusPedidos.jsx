import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Carregando, ErroBloco, Vazio } from '../components/Estados'
import { dataCurta, dinheiro, numeroPedido, rotuloStatus } from '../format'
import { useApi, useTituloDaPagina } from '../hooks'

export default function MeusPedidos() {
  useTituloDaPagina('Meus pedidos')
  const { dados, erro, carregando, recarregar } = useApi(() => api('/pedidos/meus'), [])
  const [aberto, setAberto] = useState(null)

  return (
    <div className="pagina">
      <h1 className="titulo-pagina">MEUS PEDIDOS</h1>
      {carregando && <Carregando texto="CARREGANDO PEDIDOS…" />}
      {erro && <ErroBloco erro={erro} aoTentar={recarregar} />}
      {dados && dados.length === 0 && (
        <Vazio texto="VOCÊ AINDA NÃO FEZ NENHUM PEDIDO.">
          <Link className="botao botao--contorno" to="/shop">
            IR PARA O SHOP
          </Link>
        </Vazio>
      )}
      {dados && dados.length > 0 && (
        <ul className="pedidos">
          {dados.map((p) => {
            const expandido = aberto === p.id
            return (
              <li key={p.id}>
                <button type="button" className="pedido__linha" aria-expanded={expandido} aria-controls={`pedido-${p.id}`} onClick={() => setAberto(expandido ? null : p.id)}>
                  <span>{numeroPedido(p.id)}</span>
                  <span>{dataCurta(p.criado_em)}</span>
                  <span>{dinheiro(p.valor_total)}</span>
                  <span className="pedido__status">{rotuloStatus(p.status)}</span>
                </button>
                {expandido && (
                  <ul className="lista-itens lista-itens--compacta pedido__itens" id={`pedido-${p.id}`}>
                    {p.itens.map((i) => (
                      <li key={i.opcao_id} className="item item--compacto">
                        <div className="item__foto item__foto--pequena">{i.imagem_url ? <img src={i.imagem_url} alt={`${i.nome}, ${i.marca}`} /> : <span className="card__sem-foto">SEM FOTO</span>}</div>
                        <div className="item__info">
                          <p className="item__nome">{i.nome}</p>
                          <p className="item__meta">
                            {i.tamanho} · {i.condicao.toUpperCase()} · {i.quantidade} UN.
                          </p>
                        </div>
                        <p className="item__preco">{dinheiro(i.subtotal)}</p>
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
