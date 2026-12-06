import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { Carregando, ErroBloco } from '../components/Estados'
import { dinheiro, numeroPedido, rotuloStatus } from '../format'
import { useApi, useTituloDaPagina } from '../hooks'

export default function Confirmacao() {
  const { id } = useParams()
  useTituloDaPagina('Pedido recebido')
  const { dados: p, erro, carregando, recarregar } = useApi(() => api(`/pedidos/${id}`), [id])
  if (carregando) return <Carregando />
  if (erro) return <div className="pagina"><ErroBloco erro={erro} aoTentar={erro.status === 404 ? undefined : recarregar} /></div>
  return (
    <div className="pagina pagina--estreita">
      <p className="rotulo-pequeno">PEDIDO RECEBIDO</p>
      <h1 className="titulo-pagina">PEDIDO {numeroPedido(p.id)}</h1>
      <p className="status-destaque">STATUS: {rotuloStatus(p.status)}</p>
      <p className="campo__ajuda">O pagamento é simulado: a loja marca o pedido como pago.</p>
      <ul className="lista-itens lista-itens--compacta">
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
      <p className="resumo__total">
        <span>TOTAL</span>
        <strong>{dinheiro(p.valor_total)}</strong>
      </p>
      <div className="acoes-coluna">
        <Link className="botao botao--largo" to="/meus-pedidos">
          VER MEUS PEDIDOS
        </Link>
        <Link className="botao botao--contorno botao--largo" to="/shop">
          CONTINUAR NO SHOP
        </Link>
      </div>
    </div>
  )
}
