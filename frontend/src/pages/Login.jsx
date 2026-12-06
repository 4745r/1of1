import { useState } from 'react'
import { Navigate, useSearchParams } from 'react-router-dom'
import { errosPorCampo } from '../api'
import Campo from '../components/Campo'
import { useAuth } from '../context/AuthContext'
import { useTituloDaPagina } from '../hooks'

const EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export default function Login() {
  useTituloDaPagina('Entrar')
  const { usuario, entrar, criarConta } = useAuth()
  const [params] = useSearchParams()
  const proximo = params.get('proximo')
  const destino = proximo && proximo.startsWith('/') && !proximo.startsWith('//') ? proximo : '/shop'

  const [modo, setModo] = useState('entrar')
  const [valores, setValores] = useState({ nome: '', email: '', senha: '' })
  const [erros, setErros] = useState({})
  const [erroGeral, setErroGeral] = useState('')
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={destino} replace />

  const mudar = (campo) => (e) => setValores((v) => ({ ...v, [campo]: e.target.value }))

  function validar() {
    const e = {}
    if (modo === 'criar' && valores.nome.trim().length < 2) e.nome = 'Informe seu nome (mínimo 2 letras).'
    if (!EMAIL_OK.test(valores.email.trim())) e.email = 'Informe um e-mail válido, como nome@exemplo.com.'
    if (modo === 'criar' && valores.senha.length < 8) e.senha = 'A senha precisa ter pelo menos 8 caracteres.'
    if (modo === 'entrar' && !valores.senha) e.senha = 'Informe sua senha.'
    return e
  }

  async function enviar(ev) {
    ev.preventDefault()
    setErroGeral('')
    const locais = validar()
    setErros(locais)
    if (Object.keys(locais).length) return
    setEnviando(true)
    try {
      if (modo === 'entrar') await entrar(valores.email.trim(), valores.senha)
      else await criarConta(valores.nome.trim(), valores.email.trim(), valores.senha)
    } catch (e) {
      // Erros devolvidos pela API aparecem no campo certo (ou em cima, se forem gerais).
      const doServidor = errosPorCampo(e)
      if (Object.keys(doServidor).length && e.status !== 401) setErros(doServidor)
      else setErroGeral(e.message)
    } finally {
      setEnviando(false)
    }
  }

  function trocar(novo) {
    setModo(novo)
    setErros({})
    setErroGeral('')
  }

  return (
    <div className="login">
      <div role="tablist" aria-label="Acesso" className="abas">
        <button type="button" role="tab" id="aba-entrar" aria-selected={modo === 'entrar'} aria-controls="painel-acesso" className="aba" onClick={() => trocar('entrar')}>
          ENTRAR
        </button>
        <button type="button" role="tab" id="aba-criar" aria-selected={modo === 'criar'} aria-controls="painel-acesso" className="aba" onClick={() => trocar('criar')}>
          CRIAR CONTA
        </button>
      </div>
      <form id="painel-acesso" role="tabpanel" aria-labelledby={modo === 'entrar' ? 'aba-entrar' : 'aba-criar'} noValidate onSubmit={enviar} className="formulario">
        <h1 className="sr-only">{modo === 'entrar' ? 'Entrar na sua conta' : 'Criar conta'}</h1>
        {erroGeral && (
          <p className="alerta alerta--linha" role="alert">
            {erroGeral}
          </p>
        )}
        {modo === 'criar' && <Campo id="nome" rotulo="NOME" value={valores.nome} onChange={mudar('nome')} erro={erros.nome} autoComplete="name" />}
        <Campo id="email" rotulo="E-MAIL" tipo="email" value={valores.email} onChange={mudar('email')} erro={erros.email} autoComplete="email" />
        <Campo
          id="senha"
          rotulo="SENHA"
          tipo="password"
          value={valores.senha}
          onChange={mudar('senha')}
          erro={erros.senha}
          ajuda={modo === 'criar' ? 'Mínimo de 8 caracteres.' : undefined}
          autoComplete={modo === 'entrar' ? 'current-password' : 'new-password'}
        />
        <button type="submit" className="botao botao--largo" disabled={enviando}>
          {enviando ? 'AGUARDE…' : modo === 'entrar' ? 'ENTRAR' : 'CRIAR CONTA'}
        </button>
      </form>
    </div>
  )
}
