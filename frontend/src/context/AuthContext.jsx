import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, aoExpirarSessao, tokenArmazenado } from '../api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null)
  // "carregando" só vale se há token guardado: precisamos descobrir quem é o dono dele.
  const [carregando, setCarregando] = useState(() => Boolean(tokenArmazenado.ler()))

  const sair = useCallback(() => {
    tokenArmazenado.apagar()
    setUsuario(null)
  }, [])

  useEffect(() => {
    aoExpirarSessao.chamar = sair
    if (!tokenArmazenado.ler()) return
    api('/auth/eu')
      .then(setUsuario)
      .catch(() => tokenArmazenado.apagar())
      .finally(() => setCarregando(false))
  }, [sair])

  const entrar = useCallback(async (email, senha) => {
    const { access_token } = await api('/auth/login', { metodo: 'POST', corpo: { email, senha }, auth: false })
    tokenArmazenado.gravar(access_token)
    const eu = await api('/auth/eu')
    setUsuario(eu)
    return eu
  }, [])

  const criarConta = useCallback(
    async (nome, email, senha) => {
      await api('/auth/registro', { metodo: 'POST', corpo: { nome, email, senha }, auth: false })
      return entrar(email, senha)
    },
    [entrar],
  )

  const valor = useMemo(
    () => ({ usuario, carregando, entrar, criarConta, sair, atualizarUsuario: setUsuario, ehAdmin: usuario?.papel === 'admin' }),
    [usuario, carregando, entrar, criarConta, sair],
  )
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
