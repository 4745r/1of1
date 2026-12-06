import { useState } from 'react'
import { api, errosPorCampo } from '../../api'
import Campo from '../../components/Campo'
import { Carregando, ErroBloco } from '../../components/Estados'
import { useApi } from '../../hooks'

export default function AdminCategorias() {
  return (
    <div className="duas-colunas duas-colunas--topo">
      <Bloco caminho="estilos" titulo="ESTILOS" singular="estilo" />
      <Bloco caminho="tipos-peca" titulo="TIPOS DE PEÇA" singular="tipo de peça" />
    </div>
  )
}

function Bloco({ caminho, titulo, singular }) {
  const lista = useApi(() => api(`/admin/${caminho}`), [caminho])
  const [novo, setNovo] = useState('')
  const [erro, setErro] = useState('')
  const [editando, setEditando] = useState(null) // { id, nome }
  const [aviso, setAviso] = useState('')

  async function executar(acao, mensagem) {
    setErro('')
    setAviso('')
    try {
      await acao()
      setAviso(mensagem)
      lista.recarregar()
      return true
    } catch (e) {
      const campo = errosPorCampo(e)
      // 409 (nome repetido): a mensagem da API já diz tudo, em linguagem normal.
      setErro(e.status === 409 ? e.message : campo.nome || e.message)
      return false
    }
  }

  async function criar(ev) {
    ev.preventDefault()
    if (novo.trim().length < 2) return setErro('Informe um nome com pelo menos 2 letras.')
    if (await executar(() => api(`/${caminho}`, { metodo: 'POST', corpo: { nome: novo.trim() } }), `${titulo}: criado.`)) setNovo('')
  }

  async function salvarEdicao(ev) {
    ev.preventDefault()
    const original = lista.dados.find((c) => c.id === editando.id)
    if (editando.nome.trim().length < 2) return setErro('Informe um nome com pelo menos 2 letras.')
    if (await executar(() => api(`/${caminho}/${editando.id}`, { metodo: 'PUT', corpo: { nome: editando.nome.trim(), ativo: original.ativo } }), 'Nome atualizado.')) setEditando(null)
  }

  const alternar = (c) =>
    c.ativo
      ? executar(() => api(`/${caminho}/${c.id}`, { metodo: 'DELETE' }), `"${c.nome}" desativado.`)
      : executar(() => api(`/${caminho}/${c.id}`, { metodo: 'PUT', corpo: { nome: c.nome, ativo: true } }), `"${c.nome}" reativado.`)

  return (
    <section aria-label={titulo}>
      <h2 className="subtitulo">{titulo}</h2>
      <form className="linha-form" noValidate onSubmit={criar}>
        <Campo id={`novo-${caminho}`} rotulo={`NOVO ${singular.toUpperCase()}`} value={novo} onChange={(e) => setNovo(e.target.value)} erro={!editando ? erro : ''} />
        <button type="submit" className="botao">ADICIONAR</button>
      </form>
      <p className="aviso" role="status" aria-live="polite">{aviso}</p>
      {lista.carregando && <Carregando />}
      {lista.erro && <ErroBloco erro={lista.erro} aoTentar={lista.recarregar} />}
      {lista.dados && (
        <ul className="lista-categorias">
          {lista.dados.map((c) => (
            <li key={c.id}>
              {editando?.id === c.id ? (
                <form className="linha-form" noValidate onSubmit={salvarEdicao}>
                  <Campo id={`ed-${caminho}-${c.id}`} rotulo="NOME" value={editando.nome} onChange={(e) => setEditando({ ...editando, nome: e.target.value })} erro={erro} />
                  <button type="submit" className="botao">SALVAR</button>
                  <button type="button" className="botao-texto" onClick={() => { setEditando(null); setErro('') }}>CANCELAR</button>
                </form>
              ) : (
                <>
                  <span className={c.ativo ? '' : 'status--inativo'}>{c.nome}</span>
                  <span className={`status${c.ativo ? '' : ' status--inativo'}`}>{c.ativo ? 'ATIVO' : 'INATIVO'}</span>
                  <span>
                    <button type="button" className="botao-texto" onClick={() => { setEditando({ id: c.id, nome: c.nome }); setErro('') }} aria-label={`Editar ${c.nome}`}>EDITAR</button>
                    <button type="button" className="botao-texto" onClick={() => alternar(c)} aria-label={`${c.ativo ? 'Desativar' : 'Ativar'} ${c.nome}`}>{c.ativo ? 'DESATIVAR' : 'ATIVAR'}</button>
                  </span>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
