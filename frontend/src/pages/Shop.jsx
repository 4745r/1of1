import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api'
import CardProduto from '../components/CardProduto'
import Dialog from '../components/Dialog'
import { Carregando, ErroBloco, Vazio } from '../components/Estados'
import Paginacao from '../components/Paginacao'
import { useApi, useFavoritos, useTituloDaPagina } from '../hooks'

const TAMANHOS = ['PP', 'P', 'M', 'G', 'GG', 'XG', ...Array.from({ length: 11 }, (_, i) => String(36 + i)), 'ÚNICO']
const ORDENS = [
  { valor: 'recentes', rotulo: 'MAIS RECENTES' },
  { valor: 'menor_preco', rotulo: 'MENOR PREÇO' },
  { valor: 'maior_preco', rotulo: 'MAIOR PREÇO' },
]
const TAMANHO_PAGINA = 12

function Lupa() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#0a0a0a" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true">
      <circle cx="10.5" cy="10.5" r="6.5" />
      <path d="M15.5 15.5L21 21" />
    </svg>
  )
}

export default function Shop() {
  useTituloDaPagina('Shop')
  const [params, setParams] = useSearchParams()
  const favoritos = useFavoritos()
  const [painel, setPainel] = useState(null) // 'filtrar' | 'ordenar' | 'buscar' | null

  const filtros = useMemo(
    () => ({
      busca: params.get('busca') || '',
      tipo: params.get('tipo') || '',
      estilo: params.get('estilo') || '',
      condicao: params.get('condicao') || '',
      tamanho: params.get('tamanho') || '',
      ordem: params.get('ordem') || 'recentes',
      pagina: Number(params.get('pagina')) || 1,
    }),
    [params],
  )
  const chave = params.toString()

  const catalogo = useApi(
    () => api('/produtos', { auth: false, params: { ...filtros, tamanho_pagina: TAMANHO_PAGINA } }),
    [chave],
  )
  const estilos = useApi(() => api('/estilos', { auth: false }), [])
  const tipos = useApi(() => api('/tipos-peca', { auth: false }), [])

  function aplicar(mudancas, voltarParaPrimeira = true) {
    const novo = new URLSearchParams(params)
    Object.entries(mudancas).forEach(([k, v]) => (v ? novo.set(k, v) : novo.delete(k)))
    if (voltarParaPrimeira) novo.delete('pagina')
    if (novo.get('ordem') === 'recentes') novo.delete('ordem')
    setParams(novo)
    setPainel(null)
  }

  const ativos = ['tipo', 'estilo', 'condicao', 'tamanho'].filter((k) => filtros[k]).length
  const temAlgo = ativos > 0 || filtros.busca

  const dados = catalogo.dados
  return (
    <div className="pagina">
      <h1 className="sr-only">Shop</h1>
      <div className="ferramentas">
        <div className="ferramentas__textos">
          <button type="button" className="ferramenta" onClick={() => setPainel('filtrar')} aria-haspopup="dialog">
            FILTRAR{ativos > 0 ? ` (${ativos})` : ''}
          </button>
          <button type="button" className="ferramenta" onClick={() => setPainel('ordenar')} aria-haspopup="dialog">
            ORDENAR
          </button>
        </div>
        <button type="button" className="ferramenta ferramenta--icone" aria-label="Buscar por nome" aria-haspopup="dialog" onClick={() => setPainel('buscar')}>
          <Lupa />
        </button>
      </div>

      {temAlgo && (
        <p className="resumo-busca">
          {filtros.busca && <span>BUSCA: “{filtros.busca}” </span>}
          <button type="button" className="botao-texto" onClick={() => aplicar({ busca: '', tipo: '', estilo: '', condicao: '', tamanho: '' })}>
            LIMPAR FILTROS
          </button>
        </p>
      )}

      {catalogo.carregando && <Carregando texto="CARREGANDO PEÇAS…" />}
      {catalogo.erro && <ErroBloco erro={catalogo.erro} aoTentar={catalogo.recarregar} />}
      {dados && dados.itens.length === 0 && (
        <Vazio texto={temAlgo ? 'NENHUMA PEÇA ENCONTRADA COM ESSES FILTROS.' : 'AINDA NÃO HÁ PEÇAS NA LOJA.'}>
          {temAlgo && (
            <button type="button" className="botao botao--contorno" onClick={() => aplicar({ busca: '', tipo: '', estilo: '', condicao: '', tamanho: '' })}>
              LIMPAR FILTROS
            </button>
          )}
        </Vazio>
      )}
      {dados && dados.itens.length > 0 && (
        <>
          <p className="contagem" aria-live="polite">
            {dados.total} {dados.total === 1 ? 'PEÇA' : 'PEÇAS'}
          </p>
          <ul className="grade">
            {dados.itens.map((p) => (
              <li key={p.id}>
                <CardProduto produto={p} favoritos={favoritos} />
              </li>
            ))}
          </ul>
          <Paginacao pagina={dados.pagina} paginas={dados.paginas} aoMudar={(n) => aplicar({ pagina: String(n) }, false)} />
        </>
      )}

      <PainelFiltrar aberto={painel === 'filtrar'} aoFechar={() => setPainel(null)} filtros={filtros} estilos={estilos.dados || []} tipos={tipos.dados || []} aoAplicar={aplicar} />
      <PainelOrdenar aberto={painel === 'ordenar'} aoFechar={() => setPainel(null)} ordem={filtros.ordem} aoEscolher={(ordem) => aplicar({ ordem })} />
      <PainelBuscar aberto={painel === 'buscar'} aoFechar={() => setPainel(null)} busca={filtros.busca} aoBuscar={(busca) => aplicar({ busca })} />
    </div>
  )
}

function PainelFiltrar({ aberto, aoFechar, filtros, estilos, tipos, aoAplicar }) {
  const [rascunho, setRascunho] = useState(filtros)
  useEffect(() => {
    if (aberto) setRascunho(filtros)
  }, [aberto, filtros])
  const set = (k, v) => setRascunho((r) => ({ ...r, [k]: r[k] === v ? '' : v }))

  // Função (não componente): assim os botões não são recriados a cada clique.
  const grupo = (nome, campo, opcoes) => {
    return (
      <fieldset className="grupo">
        <legend>{nome}</legend>
        <div className="opcoes">
          {opcoes.map((o) => (
            <button key={o.valor} type="button" className="opcao" aria-pressed={rascunho[campo] === String(o.valor)} onClick={() => set(campo, String(o.valor))}>
              {o.rotulo}
            </button>
          ))}
        </div>
      </fieldset>
    )
  }
  return (
    <Dialog aberto={aberto} aoFechar={aoFechar} titulo="Filtrar">
      <div className="dialog__corpo">
        {grupo('ESTILO', 'estilo', estilos.map((e) => ({ valor: e.id, rotulo: e.nome.toUpperCase() })))}
        {grupo('TIPO DE PEÇA', 'tipo', tipos.map((t) => ({ valor: t.id, rotulo: t.nome.toUpperCase() })))}
        {grupo('CONDIÇÃO', 'condicao', [{ valor: 'novo', rotulo: 'NOVO' }, { valor: 'usado', rotulo: 'USADO' }])}
        {grupo('TAMANHO', 'tamanho', TAMANHOS.map((t) => ({ valor: t, rotulo: t })))}
      </div>
      <div className="dialog__rodape">
        <button type="button" className="botao botao--contorno" onClick={() => aoAplicar({ tipo: '', estilo: '', condicao: '', tamanho: '' })}>
          LIMPAR
        </button>
        <button type="button" className="botao" onClick={() => aoAplicar({ tipo: rascunho.tipo, estilo: rascunho.estilo, condicao: rascunho.condicao, tamanho: rascunho.tamanho })}>
          APLICAR
        </button>
      </div>
    </Dialog>
  )
}

function PainelOrdenar({ aberto, aoFechar, ordem, aoEscolher }) {
  return (
    <Dialog aberto={aberto} aoFechar={aoFechar} titulo="Ordenar">
      <div className="dialog__corpo">
        <ul className="lista-escolha">
          {ORDENS.map((o) => (
            <li key={o.valor}>
              <button type="button" className="lista-escolha__item" aria-pressed={ordem === o.valor} onClick={() => aoEscolher(o.valor)}>
                {o.rotulo}
              </button>
            </li>
          ))}
        </ul>
        <p className="campo__ajuda">Peças esgotadas ficam sempre no final.</p>
      </div>
    </Dialog>
  )
}

function PainelBuscar({ aberto, aoFechar, busca, aoBuscar }) {
  const [texto, setTexto] = useState(busca)
  useEffect(() => {
    if (aberto) setTexto(busca)
  }, [aberto, busca])
  return (
    <Dialog aberto={aberto} aoFechar={aoFechar} titulo="Buscar por nome">
      <form
        className="dialog__corpo"
        onSubmit={(e) => {
          e.preventDefault()
          aoBuscar(texto.trim())
        }}
      >
        <div className="campo">
          <label className="campo__rotulo" htmlFor="busca-nome">
            NOME DA PEÇA
          </label>
          <input id="busca-nome" data-foco-inicial className="campo__entrada" type="search" value={texto} maxLength={100} onChange={(e) => setTexto(e.target.value)} />
        </div>
        <div className="dialog__rodape">
          <button type="submit" className="botao">
            BUSCAR
          </button>
        </div>
      </form>
    </Dialog>
  )
}
