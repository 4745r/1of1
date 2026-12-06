import { useState } from 'react'
import { api, errosPorCampo } from '../api'
import Campo from './Campo'
import { dinheiro } from '../format'

const OPCAO_VAZIA = { tamanho: '', condicao: 'novo', preco: '', estoque: '1' }

// Valida no cliente (as regras de verdade ficam na API e no banco: preço > 0, estoque >= 0).
function validarOpcao(o) {
  const e = {}
  if (!o.tamanho.trim()) e.tamanho = 'Informe o tamanho.'
  const preco = Number(String(o.preco).replace(',', '.'))
  if (!(preco > 0)) e.preco = 'O preço precisa ser maior que zero.'
  const estoque = Number(o.estoque)
  if (!Number.isInteger(estoque) || estoque < 0) e.estoque = 'O estoque precisa ser um número inteiro, zero ou mais.'
  return e
}

const paraApi = (o) => ({
  tamanho: o.tamanho.trim(),
  condicao: o.condicao,
  preco: String(o.preco).replace(',', '.'),
  estoque: Number(o.estoque),
})

export default function FormProduto({ produto, estilos, tipos, aoSalvar, aoCancelar }) {
  const editando = Boolean(produto)
  const [v, setV] = useState({
    nome: produto?.nome || '',
    marca: produto?.marca || '',
    descricao: produto?.descricao || '',
    imagem_url: produto?.imagem_url || '',
    tipo_peca_id: produto?.tipo_peca.id ? String(produto.tipo_peca.id) : '',
    estilo_ids: produto ? produto.estilos.map((e) => e.id) : [],
    ativo: produto ? produto.ativo : true,
  })
  const [opcoes, setOpcoes] = useState([{ ...OPCAO_VAZIA }])
  const [erros, setErros] = useState({})
  const [errosOpcoes, setErrosOpcoes] = useState([])
  const [salvando, setSalvando] = useState(false)

  const set = (campo) => (e) => setV((x) => ({ ...x, [campo]: e.target.value }))
  const alternarEstilo = (id) => setV((x) => ({ ...x, estilo_ids: x.estilo_ids.includes(id) ? x.estilo_ids.filter((i) => i !== id) : [...x.estilo_ids, id] }))

  async function enviar(ev) {
    ev.preventDefault()
    const e = {}
    if (v.nome.trim().length < 2) e.nome = 'Informe o nome (mínimo 2 letras).'
    if (!v.marca.trim()) e.marca = 'Informe a marca.'
    if (!v.tipo_peca_id) e.tipo_peca_id = 'Escolha o tipo de peça.'
    if (v.imagem_url.trim() && !/^(https?:\/\/\S+|\/(?!\/)[\w\-./]+)$/i.test(v.imagem_url.trim())) e.imagem_url = 'Use uma URL (http:// ou https://) ou um caminho como /produtos/foto.jpg.'
    const eo = editando ? [] : opcoes.map(validarOpcao)
    setErros(e)
    setErrosOpcoes(eo)
    if (Object.keys(e).length || eo.some((x) => Object.keys(x).length)) return

    const corpo = {
      nome: v.nome.trim(),
      marca: v.marca.trim(),
      descricao: v.descricao,
      imagem_url: v.imagem_url.trim() || null,
      tipo_peca_id: Number(v.tipo_peca_id),
      estilo_ids: v.estilo_ids,
    }
    setSalvando(true)
    try {
      if (editando) await api(`/produtos/${produto.id}`, { metodo: 'PUT', corpo: { ...corpo, ativo: v.ativo } })
      else await api('/produtos', { metodo: 'POST', corpo: { ...corpo, opcoes: opcoes.map(paraApi) } })
      aoSalvar()
    } catch (er) {
      const doServidor = errosPorCampo(er)
      setErros(Object.keys(doServidor).length ? doServidor : { geral: er.message })
    } finally {
      setSalvando(false)
    }
  }

  return (
    <form className="formulario formulario--admin" noValidate onSubmit={enviar}>
      <h2 className="subtitulo">{editando ? `EDITAR: ${produto.nome}` : 'NOVO PRODUTO'}</h2>
      {erros.geral && <p className="alerta alerta--linha" role="alert">{erros.geral}</p>}
      <div className="duas-colunas">
        <Campo id="p-nome" rotulo="NOME" value={v.nome} onChange={set('nome')} erro={erros.nome} />
        <Campo id="p-marca" rotulo="MARCA" value={v.marca} onChange={set('marca')} erro={erros.marca} />
      </div>
      <Campo id="p-desc" rotulo="DESCRIÇÃO" area value={v.descricao} onChange={set('descricao')} erro={erros.descricao} />
      <Campo id="p-img" rotulo="FOTO (URL OU CAMINHO)" value={v.imagem_url} onChange={set('imagem_url')} erro={erros.imagem_url} placeholder="https://... ou /produtos/foto.jpg" />
      <Campo id="p-tipo" rotulo="TIPO DE PEÇA" value={v.tipo_peca_id} onChange={set('tipo_peca_id')} erro={erros.tipo_peca_id}>
        <option value="">Escolha…</option>
        {tipos.map((t) => (
          <option key={t.id} value={t.id}>
            {t.nome}
            {t.ativo ? '' : ' (desativado)'}
          </option>
        ))}
      </Campo>
      <fieldset className="grupo">
        <legend>ESTILOS</legend>
        <div className="opcoes">
          {estilos.map((e) => (
            <label key={e.id} className="marca-check">
              <input type="checkbox" checked={v.estilo_ids.includes(e.id)} onChange={() => alternarEstilo(e.id)} />
              {e.nome}
              {e.ativo ? '' : ' (desativado)'}
            </label>
          ))}
        </div>
        {erros.estilo_ids && <p className="campo__erro" role="alert">{erros.estilo_ids}</p>}
      </fieldset>
      {editando && (
        <label className="marca-check">
          <input type="checkbox" checked={v.ativo} onChange={(e) => setV({ ...v, ativo: e.target.checked })} />
          Produto ativo (aparece no catálogo)
        </label>
      )}

      {!editando && (
        <fieldset className="grupo">
          <legend>OPÇÕES (TAMANHO + CONDIÇÃO, COM PREÇO E ESTOQUE)</legend>
          {erros.opcoes && <p className="campo__erro" role="alert">{erros.opcoes}</p>}
          {opcoes.map((o, i) => (
            <div className="linha-opcao" key={i}>
              <Campo id={`o-tam-${i}`} rotulo="TAMANHO" value={o.tamanho} onChange={(e) => setOpcoes(opcoes.map((x, j) => (j === i ? { ...x, tamanho: e.target.value } : x)))} erro={errosOpcoes[i]?.tamanho} placeholder="M, 42, ÚNICO" />
              <Campo id={`o-cond-${i}`} rotulo="CONDIÇÃO" value={o.condicao} onChange={(e) => setOpcoes(opcoes.map((x, j) => (j === i ? { ...x, condicao: e.target.value } : x)))}>
                <option value="novo">Novo</option>
                <option value="usado">Usado</option>
              </Campo>
              <Campo id={`o-preco-${i}`} rotulo="PREÇO (R$)" inputMode="decimal" value={o.preco} onChange={(e) => setOpcoes(opcoes.map((x, j) => (j === i ? { ...x, preco: e.target.value } : x)))} erro={errosOpcoes[i]?.preco} placeholder="129,90" />
              <Campo id={`o-est-${i}`} rotulo="ESTOQUE" tipo="number" min="0" value={o.estoque} onChange={(e) => setOpcoes(opcoes.map((x, j) => (j === i ? { ...x, estoque: e.target.value } : x)))} erro={errosOpcoes[i]?.estoque} ajuda={o.estoque === '1' ? 'Peça única' : undefined} />
              {opcoes.length > 1 && (
                <button type="button" className="botao-texto" onClick={() => setOpcoes(opcoes.filter((_, j) => j !== i))} aria-label={`Remover opção ${i + 1}`}>
                  REMOVER
                </button>
              )}
            </div>
          ))}
          <button type="button" className="botao botao--contorno" onClick={() => setOpcoes([...opcoes, { ...OPCAO_VAZIA }])}>
            + OUTRA OPÇÃO
          </button>
        </fieldset>
      )}

      <div className="acoes">
        <button type="submit" className="botao" disabled={salvando}>
          {salvando ? 'SALVANDO…' : editando ? 'SALVAR PRODUTO' : 'CRIAR PRODUTO'}
        </button>
        <button type="button" className="botao botao--contorno" onClick={aoCancelar}>
          CANCELAR
        </button>
      </div>
    </form>
  )
}

// Opções de um produto existente: ajustar preço e estoque, remover (se nunca vendida) e acrescentar.
// A mensagem fica no pai: depois de salvar o editor é recriado com os dados novos e perderia o aviso.
export function OpcoesEditor({ produto, aoMudar, mensagem, aoMensagem }) {
  const [rascunhos, setRascunhos] = useState(() => Object.fromEntries(produto.opcoes.map((o) => [o.id, { preco: o.preco, estoque: String(o.estoque) }])))
  const [nova, setNova] = useState({ ...OPCAO_VAZIA })
  const [errosNova, setErrosNova] = useState({})
  const msg = mensagem || { tipo: '', texto: '' }
  const setMsg = aoMensagem

  async function salvar(o) {
    const r = rascunhos[o.id]
    const e = validarOpcao({ tamanho: o.tamanho, ...r })
    if (e.preco || e.estoque) return setMsg({ tipo: 'erro', texto: e.preco || e.estoque })
    try {
      await api(`/opcoes/${o.id}`, { metodo: 'PUT', corpo: { preco: String(r.preco).replace(',', '.'), estoque: Number(r.estoque) } })
      setMsg({ tipo: 'ok', texto: `Opção ${o.tamanho} / ${o.condicao} atualizada.` })
      aoMudar()
    } catch (er) {
      setMsg({ tipo: 'erro', texto: er.message })
    }
  }

  async function remover(o) {
    try {
      await api(`/opcoes/${o.id}`, { metodo: 'DELETE' })
      setMsg({ tipo: 'ok', texto: `Opção ${o.tamanho} / ${o.condicao} removida.` })
      aoMudar()
    } catch (er) {
      setMsg({ tipo: 'erro', texto: er.message })
    }
  }

  async function adicionar(ev) {
    ev.preventDefault()
    const e = validarOpcao(nova)
    setErrosNova(e)
    if (Object.keys(e).length) return
    try {
      await api(`/produtos/${produto.id}/opcoes`, { metodo: 'POST', corpo: paraApi(nova) })
      setNova({ ...OPCAO_VAZIA })
      setMsg({ tipo: 'ok', texto: 'Opção adicionada.' })
      aoMudar()
    } catch (er) {
      setMsg({ tipo: 'erro', texto: er.message })
    }
  }

  return (
    <section className="opcoes-editor" aria-label={`Opções de ${produto.nome}`}>
      <h3 className="subtitulo">OPÇÕES E ESTOQUE</h3>
      <div className="rolagem">
        <table className="tabela">
          <thead>
            <tr>
              <th scope="col">TAMANHO</th>
              <th scope="col">CONDIÇÃO</th>
              <th scope="col">PREÇO (R$)</th>
              <th scope="col">ESTOQUE</th>
              <th scope="col">AÇÕES</th>
            </tr>
          </thead>
          <tbody>
            {produto.opcoes.map((o) => (
              <tr key={o.id}>
                <td>{o.tamanho}</td>
                <td>{o.condicao.toUpperCase()}</td>
                <td>
                  <input className="campo__entrada campo__entrada--curto" aria-label={`Preço de ${o.tamanho} ${o.condicao}`} inputMode="decimal" value={rascunhos[o.id]?.preco ?? ''} onChange={(e) => setRascunhos({ ...rascunhos, [o.id]: { ...rascunhos[o.id], preco: e.target.value } })} />
                </td>
                <td>
                  <input className="campo__entrada campo__entrada--curto" aria-label={`Estoque de ${o.tamanho} ${o.condicao}`} type="number" min="0" value={rascunhos[o.id]?.estoque ?? ''} onChange={(e) => setRascunhos({ ...rascunhos, [o.id]: { ...rascunhos[o.id], estoque: e.target.value } })} />
                </td>
                <td>
                  <button type="button" className="botao-texto" onClick={() => salvar(o)}>SALVAR</button>
                  <button type="button" className="botao-texto" onClick={() => remover(o)}>APAGAR</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="campo__ajuda">Opção que já foi vendida não pode ser apagada: zere o estoque. Tamanho e condição não mudam depois de criados.</p>
      <form className="linha-opcao" noValidate onSubmit={adicionar}>
        <Campo id="n-tam" rotulo="TAMANHO" value={nova.tamanho} onChange={(e) => setNova({ ...nova, tamanho: e.target.value })} erro={errosNova.tamanho} placeholder="M, 42, ÚNICO" />
        <Campo id="n-cond" rotulo="CONDIÇÃO" value={nova.condicao} onChange={(e) => setNova({ ...nova, condicao: e.target.value })}>
          <option value="novo">Novo</option>
          <option value="usado">Usado</option>
        </Campo>
        <Campo id="n-preco" rotulo="PREÇO (R$)" inputMode="decimal" value={nova.preco} onChange={(e) => setNova({ ...nova, preco: e.target.value })} erro={errosNova.preco} />
        <Campo id="n-est" rotulo="ESTOQUE" tipo="number" min="0" value={nova.estoque} onChange={(e) => setNova({ ...nova, estoque: e.target.value })} erro={errosNova.estoque} />
        <button type="submit" className="botao botao--contorno">+ ADICIONAR OPÇÃO</button>
      </form>
      <p className={msg.tipo === 'erro' ? 'campo__erro' : 'aviso'} role={msg.tipo === 'erro' ? 'alert' : 'status'}>{msg.texto}</p>
      <p className="campo__ajuda">Preço atual mais baixo em estoque: {dinheiro(Math.min(...produto.opcoes.map((o) => Number(o.preco))))}</p>
    </section>
  )
}
