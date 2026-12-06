import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { Carregando, ErroBloco } from '../components/Estados'
import { useCart } from '../context/CartContext'
import { dinheiro } from '../format'
import { useApi, useTituloDaPagina } from '../hooks'

export default function Produto() {
  const { id } = useParams()
  const { dados: p, erro, carregando, recarregar } = useApi(() => api(`/produtos/${id}`, { auth: false }), [id])
  useTituloDaPagina(p?.nome)
  if (carregando) return <Carregando texto="CARREGANDO PEÇA…" />
  if (erro) {
    return (
      <div className="pagina">
        <ErroBloco erro={erro} aoTentar={erro.status === 404 ? undefined : recarregar} />
        <p className="estado">
          <Link className="botao botao--contorno" to="/shop">
            VOLTAR AO SHOP
          </Link>
        </p>
      </div>
    )
  }
  return <DetalheProduto produto={p} />
}

function DetalheProduto({ produto: p }) {
  const { itens, adicionar } = useCart()
  const [condicao, setCondicao] = useState('')
  const [tamanho, setTamanho] = useState('')
  const [aviso, setAviso] = useState('')

  const condicoes = useMemo(() => [...new Set(p.opcoes.map((o) => o.condicao))].sort((a, b) => (a === 'novo' ? -1 : 1) - (b === 'novo' ? -1 : 1)), [p])
  const doEstado = useMemo(() => p.opcoes.filter((o) => o.condicao === condicao), [p, condicao])
  const opcao = p.opcoes.find((o) => o.condicao === condicao && o.tamanho === tamanho)

  // Seleção inicial: a primeira opção com estoque (ou a primeira, se tudo esgotou).
  useEffect(() => {
    const inicial = p.opcoes.find((o) => o.estoque > 0) || p.opcoes[0]
    setCondicao(inicial.condicao)
    setTamanho(inicial.tamanho)
    setAviso('')
  }, [p])

  function escolherCondicao(nova) {
    setCondicao(nova)
    const naNova = p.opcoes.filter((o) => o.condicao === nova)
    const mantem = naNova.find((o) => o.tamanho === tamanho && o.estoque > 0)
    setTamanho((mantem || naNova.find((o) => o.estoque > 0) || naNova[0]).tamanho)
    setAviso('')
  }

  const noCarrinho = opcao ? itens.find((i) => i.opcao_id === opcao.id) : null
  const esgotadaAgora = !opcao || opcao.estoque === 0
  const jaNoLimite = Boolean(noCarrinho && noCarrinho.quantidade >= opcao.estoque)

  function adicionarASacola() {
    adicionar({
      opcao_id: opcao.id,
      produto_id: p.id,
      nome: p.nome,
      marca: p.marca,
      imagem_url: p.imagem_url,
      tamanho: opcao.tamanho,
      condicao: opcao.condicao,
      preco: opcao.preco,
      estoque: opcao.estoque,
    })
    setAviso(`${p.nome} (${opcao.tamanho}, ${opcao.condicao.toUpperCase()}) foi adicionada à sacola.`)
  }

  return (
    <div className="pagina">
      <Link className="voltar" to="/shop">
        ← SHOP
      </Link>
      <div className="detalhe">
        <div className={`detalhe__foto${p.esgotado ? ' detalhe__foto--esgotado' : ''}`}>
          {p.imagem_url ? <img src={p.imagem_url} alt={`${p.nome}, ${p.marca}`} /> : <span className="card__sem-foto">SEM FOTO</span>}
          {opcao && opcao.estoque === 1 && <span className="selo selo--grande">ÚLTIMA PEÇA</span>}
          {p.esgotado && <span className="card__esgotado">ESGOTADO</span>}
        </div>
        <section className="detalhe__info" aria-labelledby="titulo-peca">
          <p className="card__marca">{p.marca}</p>
          <h1 id="titulo-peca" className="titulo-peca">
            {p.nome}
          </h1>
          <p className="preco-grande">{opcao ? dinheiro(opcao.preco) : dinheiro(p.preco_a_partir)}</p>

          <fieldset className="grupo">
            <legend>CONDIÇÃO</legend>
            <div className="opcoes">
              {condicoes.map((c) => (
                <button key={c} type="button" className="opcao" aria-pressed={condicao === c} onClick={() => escolherCondicao(c)}>
                  {c.toUpperCase()}
                </button>
              ))}
            </div>
          </fieldset>

          <fieldset className="grupo">
            <legend>TAMANHO</legend>
            <div className="opcoes">
              {doEstado.map((o) => (
                <button
                  key={o.id}
                  type="button"
                  className={`opcao${o.estoque === 0 ? ' opcao--riscada' : ''}`}
                  aria-pressed={tamanho === o.tamanho}
                  disabled={o.estoque === 0}
                  aria-label={o.estoque === 0 ? `${o.tamanho}, esgotado` : o.tamanho}
                  onClick={() => {
                    setTamanho(o.tamanho)
                    setAviso('')
                  }}
                >
                  {o.tamanho}
                </button>
              ))}
            </div>
          </fieldset>

          {esgotadaAgora ? (
            <button type="button" className="botao botao--largo" disabled>
              ESGOTADO
            </button>
          ) : jaNoLimite ? (
            <>
              <button type="button" className="botao botao--largo" disabled>
                {opcao.estoque === 1 ? 'PEÇA JÁ ESTÁ NA SACOLA' : 'QUANTIDADE MÁXIMA NA SACOLA'}
              </button>
              <Link className="botao botao--contorno botao--largo" to="/sacola">
                VER SACOLA
              </Link>
            </>
          ) : (
            <button type="button" className="botao botao--largo" onClick={adicionarASacola}>
              ADICIONAR À SACOLA
            </button>
          )}
          <p className="aviso" role="status" aria-live="polite">
            {aviso}
          </p>

          <div className="grupo">
            <p className="grupo__titulo">DESCRIÇÃO</p>
            <p className="descricao">{p.descricao || 'Sem descrição.'}</p>
          </div>
        </section>
      </div>
    </div>
  )
}
