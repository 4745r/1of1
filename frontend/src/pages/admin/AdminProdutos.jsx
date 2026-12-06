import { useState } from 'react'
import { api } from '../../api'
import { Carregando, ErroBloco, Vazio } from '../../components/Estados'
import FormProduto, { OpcoesEditor } from '../../components/FormProduto'
import Paginacao from '../../components/Paginacao'
import { useApi } from '../../hooks'

export default function AdminProdutos() {
  const [pagina, setPagina] = useState(1)
  const [busca, setBusca] = useState('')
  const [filtroAtivo, setFiltroAtivo] = useState('')
  const [modo, setModo] = useState(null) // null | 'novo' | { editar: id }
  const [aviso, setAviso] = useState('')
  const [msgOpcoes, setMsgOpcoes] = useState(null)

  const lista = useApi(() => api('/admin/produtos', { params: { pagina, busca, ativo: filtroAtivo, tamanho_pagina: 20 } }), [pagina, busca, filtroAtivo])
  const estilos = useApi(() => api('/admin/estilos'), [])
  const tipos = useApi(() => api('/admin/tipos-peca'), [])
  const idEditando = modo && modo.editar
  const detalhe = useApi(() => (idEditando ? api(`/admin/produtos/${idEditando}`) : Promise.resolve(null)), [idEditando])

  async function alternarAtivo(p) {
    setAviso('')
    try {
      if (p.ativo) await api(`/produtos/${p.id}`, { metodo: 'DELETE' })
      else {
        const d = await api(`/admin/produtos/${p.id}`)
        await api(`/produtos/${p.id}`, { metodo: 'PUT', corpo: { nome: d.nome, marca: d.marca, descricao: d.descricao, imagem_url: d.imagem_url, tipo_peca_id: d.tipo_peca.id, estilo_ids: d.estilos.map((e) => e.id), ativo: true } })
      }
      setAviso(p.ativo ? `"${p.nome}" foi desativado.` : `"${p.nome}" foi reativado.`)
      lista.recarregar()
    } catch (e) {
      setAviso(e.message)
    }
  }

  function aposSalvar() {
    setModo(null)
    setAviso('Produto salvo.')
    lista.recarregar()
  }

  const dados = lista.dados
  return (
    <section aria-label="Produtos">
      <div className="barra-admin">
        <div className="barra-admin__filtros">
          <div className="campo">
            <label className="campo__rotulo" htmlFor="a-busca">BUSCAR PELO NOME</label>
            <input id="a-busca" className="campo__entrada" type="search" value={busca} onChange={(e) => { setBusca(e.target.value); setPagina(1) }} />
          </div>
          <div className="campo">
            <label className="campo__rotulo" htmlFor="a-ativo">STATUS</label>
            <select id="a-ativo" className="campo__entrada" value={filtroAtivo} onChange={(e) => { setFiltroAtivo(e.target.value); setPagina(1) }}>
              <option value="">Todos</option>
              <option value="true">Ativos</option>
              <option value="false">Desativados</option>
            </select>
          </div>
        </div>
        <button type="button" className="botao" onClick={() => setModo('novo')}>+ NOVO PRODUTO</button>
      </div>
      <p className="aviso" role="status" aria-live="polite">{aviso}</p>

      {modo === 'novo' && <FormProduto estilos={estilos.dados || []} tipos={tipos.dados || []} aoSalvar={aposSalvar} aoCancelar={() => setModo(null)} />}
      {idEditando && detalhe.carregando && <Carregando />}
      {idEditando && detalhe.dados && (
        <>
          <FormProduto key={`f-${detalhe.dados.id}`} produto={detalhe.dados} estilos={estilos.dados || []} tipos={tipos.dados || []} aoSalvar={aposSalvar} aoCancelar={() => setModo(null)} />
          <OpcoesEditor key={`o-${detalhe.dados.id}-${detalhe.dados.opcoes.map((o) => `${o.id}:${o.preco}:${o.estoque}`).join(',')}`} produto={detalhe.dados} mensagem={msgOpcoes} aoMensagem={setMsgOpcoes} aoMudar={() => { detalhe.recarregar(); lista.recarregar() }} />
        </>
      )}

      {lista.carregando && <Carregando texto="CARREGANDO PRODUTOS…" />}
      {lista.erro && <ErroBloco erro={lista.erro} aoTentar={lista.recarregar} />}
      {dados && dados.itens.length === 0 && <Vazio texto="NENHUM PRODUTO ENCONTRADO." />}
      {dados && dados.itens.length > 0 && (
        <>
          <div className="rolagem">
            <table className="tabela">
              <caption className="sr-only">Produtos cadastrados</caption>
              <thead>
                <tr>
                  <th scope="col">FOTO</th>
                  <th scope="col">NOME</th>
                  <th scope="col">TIPO</th>
                  <th scope="col">ESTILOS</th>
                  <th scope="col">ESTOQUE</th>
                  <th scope="col">STATUS</th>
                  <th scope="col">AÇÕES</th>
                </tr>
              </thead>
              <tbody>
                {dados.itens.map((p) => (
                  <tr key={p.id}>
                    <td>{p.imagem_url ? <img className="miniatura" src={p.imagem_url} alt={`${p.nome}`} /> : <span className="miniatura miniatura--vazia" aria-label="Sem foto" />}</td>
                    <td><strong>{p.nome}</strong><br /><span className="campo__ajuda">{p.marca}</span></td>
                    <td>{p.tipo_peca.nome}</td>
                    <td>{p.estilos.map((e) => e.nome).join(', ') || '—'}</td>
                    <td>{p.estoque_total}{p.n_opcoes === 0 ? ' (sem opções)' : ''}</td>
                    <td><span className={`status${p.ativo ? '' : ' status--inativo'}`}>{p.ativo ? 'ATIVO' : 'INATIVO'}</span></td>
                    <td>
                      <button type="button" className="botao-texto" onClick={() => { setMsgOpcoes(null); setModo({ editar: p.id }) }} aria-label={`Editar ${p.nome}`}>EDITAR</button>
                      <button type="button" className="botao-texto" onClick={() => alternarAtivo(p)} aria-label={`${p.ativo ? 'Desativar' : 'Ativar'} ${p.nome}`}>{p.ativo ? 'DESATIVAR' : 'ATIVAR'}</button>
                    </td>
                  </tr>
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
