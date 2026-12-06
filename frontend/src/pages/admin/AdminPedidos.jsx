import { Fragment, useState } from 'react'
import { api } from '../../api'
import { Carregando, ErroBloco, Vazio } from '../../components/Estados'
import Paginacao from '../../components/Paginacao'
import { dataCurta, dinheiro, numeroPedido, rotuloStatus, STATUS } from '../../format'
import { useApi } from '../../hooks'

// Espelho das transições da API (a API é quem decide; isto só evita opções inúteis).
const PROXIMOS = {
  aguardando_pagamento: ['pago', 'cancelado'],
  pago: ['enviado', 'cancelado'],
  enviado: ['entregue'],
  entregue: [],
  cancelado: [],
}

export default function AdminPedidos() {
  const [pagina, setPagina] = useState(1)
  const [status, setStatus] = useState('')
  const [aberto, setAberto] = useState(null)
  const [aviso, setAviso] = useState({ tipo: '', texto: '' })
  const lista = useApi(() => api('/pedidos', { params: { pagina, status, tamanho_pagina: 20 } }), [pagina, status])

  async function mudar(pedido, novo) {
    setAviso({ tipo: '', texto: '' })
    try {
      await api(`/pedidos/${pedido.id}/status`, { metodo: 'PATCH', corpo: { status: novo } })
      setAviso({ tipo: 'ok', texto: `Pedido ${numeroPedido(pedido.id)}: ${rotuloStatus(novo)}.${novo === 'cancelado' ? ' As peças voltaram ao estoque.' : ''}` })
      lista.recarregar()
    } catch (e) {
      setAviso({ tipo: 'erro', texto: e.message })
    }
  }

  const dados = lista.dados
  return (
    <section aria-label="Pedidos">
      <div className="barra-admin">
        <div className="campo">
          <label className="campo__rotulo" htmlFor="f-status">FILTRAR POR STATUS</label>
          <select id="f-status" className="campo__entrada" value={status} onChange={(e) => { setStatus(e.target.value); setPagina(1) }}>
            <option value="">Todos</option>
            {Object.entries(STATUS).map(([valor, rotulo]) => (
              <option key={valor} value={valor}>{rotulo}</option>
            ))}
          </select>
        </div>
      </div>
      <p className={aviso.tipo === 'erro' ? 'campo__erro' : 'aviso'} role={aviso.tipo === 'erro' ? 'alert' : 'status'} aria-live="polite">{aviso.texto}</p>
      {lista.carregando && <Carregando texto="CARREGANDO PEDIDOS…" />}
      {lista.erro && <ErroBloco erro={lista.erro} aoTentar={lista.recarregar} />}
      {dados && dados.itens.length === 0 && <Vazio texto="NENHUM PEDIDO ENCONTRADO." />}
      {dados && dados.itens.length > 0 && (
        <>
          <div className="rolagem">
            <table className="tabela">
              <caption className="sr-only">Pedidos</caption>
              <thead>
                <tr>
                  <th scope="col">PEDIDO</th>
                  <th scope="col">DATA</th>
                  <th scope="col">CLIENTE</th>
                  <th scope="col">TOTAL</th>
                  <th scope="col">STATUS</th>
                  <th scope="col">AÇÕES</th>
                </tr>
              </thead>
              <tbody>
                {dados.itens.map((p) => (
                  <Fragment key={p.id}>
                    <tr>
                      <td>
                        <button type="button" className="botao-texto" aria-expanded={aberto === p.id} onClick={() => setAberto(aberto === p.id ? null : p.id)}>
                          {numeroPedido(p.id)} {aberto === p.id ? '▲' : '▼'}
                        </button>
                      </td>
                      <td>{dataCurta(p.criado_em)}</td>
                      <td>{p.cliente_nome}<br /><span className="campo__ajuda">{p.cliente_email}</span></td>
                      <td>{dinheiro(p.valor_total)}</td>
                      <td><span className="status">{rotuloStatus(p.status)}</span></td>
                      <td>
                        {PROXIMOS[p.status].length === 0 ? (
                          <span className="campo__ajuda">—</span>
                        ) : (
                          PROXIMOS[p.status].map((s) => (
                            <button key={s} type="button" className="botao-texto" onClick={() => mudar(p, s)} aria-label={`Pedido ${numeroPedido(p.id)}: marcar como ${rotuloStatus(s)}`}>
                              {s === 'cancelado' ? 'CANCELAR' : `MARCAR ${rotuloStatus(s)}`}
                            </button>
                          ))
                        )}
                      </td>
                    </tr>
                    {aberto === p.id && (
                      <tr>
                        <td colSpan={6}>
                          <ul className="itens-admin">
                            {p.itens.map((i) => (
                              <li key={i.opcao_id}>
                                {i.nome} ({i.tamanho}, {i.condicao.toUpperCase()}) × {i.quantidade} · {dinheiro(i.preco_unitario)} cada
                              </li>
                            ))}
                          </ul>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
          <Paginacao pagina={dados.pagina} paginas={dados.paginas} aoMudar={setPagina} />
        </>
      )}
    </section>
  )
}
