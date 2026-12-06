import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errosPorCampo } from '../api'
import Campo from '../components/Campo'
import { useAuth } from '../context/AuthContext'
import { useTituloDaPagina } from '../hooks'

const EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export default function Perfil() {
  useTituloDaPagina('Perfil')
  const { usuario, atualizarUsuario, sair } = useAuth()
  const navigate = useNavigate()

  const [dados, setDados] = useState({ nome: usuario.nome, email: usuario.email })
  const [erros, setErros] = useState({})
  const [msg, setMsg] = useState('')
  const [salvando, setSalvando] = useState(false)

  const [mostrarSenha, setMostrarSenha] = useState(false)
  const [senhas, setSenhas] = useState({ senha_atual: '', nova_senha: '' })
  const [errosSenha, setErrosSenha] = useState({})
  const [msgSenha, setMsgSenha] = useState('')

  async function salvar(ev) {
    ev.preventDefault()
    setMsg('')
    const e = {}
    if (dados.nome.trim().length < 2) e.nome = 'Informe seu nome (mínimo 2 letras).'
    if (!EMAIL_OK.test(dados.email.trim())) e.email = 'Informe um e-mail válido.'
    setErros(e)
    if (Object.keys(e).length) return
    setSalvando(true)
    try {
      const novo = await api('/auth/eu', { metodo: 'PATCH', corpo: { nome: dados.nome.trim(), email: dados.email.trim() } })
      atualizarUsuario(novo)
      setDados({ nome: novo.nome, email: novo.email })
      setMsg('PERFIL ATUALIZADO.')
    } catch (er) {
      const doServidor = errosPorCampo(er)
      if (Object.keys(doServidor).length) setErros(doServidor)
      else setErros({ geral: er.message })
    } finally {
      setSalvando(false)
    }
  }

  async function trocarSenha(ev) {
    ev.preventDefault()
    setMsgSenha('')
    const e = {}
    if (!senhas.senha_atual) e.senha_atual = 'Informe a senha atual.'
    if (senhas.nova_senha.length < 8) e.nova_senha = 'A nova senha precisa ter pelo menos 8 caracteres.'
    setErrosSenha(e)
    if (Object.keys(e).length) return
    try {
      await api('/auth/eu/senha', { metodo: 'POST', corpo: senhas })
      setSenhas({ senha_atual: '', nova_senha: '' })
      setMostrarSenha(false)
      setMsgSenha('SENHA ALTERADA.')
    } catch (er) {
      const doServidor = errosPorCampo(er)
      setErrosSenha(Object.keys(doServidor).length ? doServidor : { geral: er.message })
    }
  }

  return (
    <div className="pagina pagina--estreita">
      <h1 className="titulo-pagina">PERFIL</h1>
      <form className="formulario" noValidate onSubmit={salvar}>
        {erros.geral && <p className="alerta alerta--linha" role="alert">{erros.geral}</p>}
        <Campo id="perfil-nome" rotulo="NOME" value={dados.nome} onChange={(e) => setDados({ ...dados, nome: e.target.value })} erro={erros.nome} autoComplete="name" />
        <Campo id="perfil-email" rotulo="E-MAIL" tipo="email" value={dados.email} onChange={(e) => setDados({ ...dados, email: e.target.value })} erro={erros.email} autoComplete="email" />
        <button type="submit" className="botao botao--largo" disabled={salvando}>
          {salvando ? 'SALVANDO…' : 'SALVAR'}
        </button>
        <p className="aviso" role="status" aria-live="polite">{msg}</p>
      </form>

      <div className="separador">
        {!mostrarSenha ? (
          <button type="button" className="botao botao--contorno botao--largo" onClick={() => setMostrarSenha(true)}>
            ALTERAR SENHA
          </button>
        ) : (
          <form className="formulario" noValidate onSubmit={trocarSenha}>
            {errosSenha.geral && <p className="alerta alerta--linha" role="alert">{errosSenha.geral}</p>}
            <Campo id="senha-atual" rotulo="SENHA ATUAL" tipo="password" value={senhas.senha_atual} onChange={(e) => setSenhas({ ...senhas, senha_atual: e.target.value })} erro={errosSenha.senha_atual} autoComplete="current-password" />
            <Campo id="nova-senha" rotulo="NOVA SENHA" tipo="password" value={senhas.nova_senha} onChange={(e) => setSenhas({ ...senhas, nova_senha: e.target.value })} erro={errosSenha.nova_senha} ajuda="Mínimo de 8 caracteres." autoComplete="new-password" />
            <button type="submit" className="botao botao--largo">
              CONFIRMAR NOVA SENHA
            </button>
            <button type="button" className="botao-texto" onClick={() => setMostrarSenha(false)}>
              CANCELAR
            </button>
          </form>
        )}
        <p className="aviso" role="status" aria-live="polite">{msgSenha}</p>
        <button
          type="button"
          className="botao-texto botao-texto--sair"
          onClick={() => {
            sair()
            navigate('/')
          }}
        >
          SAIR
        </button>
      </div>
    </div>
  )
}
