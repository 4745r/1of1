// Cliente da API. Toda chamada passa por aqui: erros viram ApiError com o formato padrão da API.
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

const CHAVE_TOKEN = '1of1:token'

export const tokenArmazenado = {
  ler: () => localStorage.getItem(CHAVE_TOKEN),
  gravar: (t) => localStorage.setItem(CHAVE_TOKEN, t),
  apagar: () => localStorage.removeItem(CHAVE_TOKEN),
}

export class ApiError extends Error {
  constructor(status, erro) {
    super(erro?.mensagem || 'Não foi possível falar com o servidor.')
    this.status = status
    this.codigo = erro?.codigo || 'erro'
    this.detalhes = erro?.detalhes || []
  }
}

// Quem escuta é o AuthContext: 401 numa rota autenticada = sessão expirada.
export const aoExpirarSessao = { chamar: () => {} }

export async function api(caminho, { metodo = 'GET', corpo, params, auth = true } = {}) {
  const url = new URL(API_URL + caminho)
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, v)
    })
  }
  const headers = {}
  if (corpo !== undefined) headers['Content-Type'] = 'application/json'
  const token = tokenArmazenado.ler()
  if (auth && token) headers.Authorization = `Bearer ${token}`

  let resposta
  try {
    resposta = await fetch(url, { method: metodo, headers, body: corpo !== undefined ? JSON.stringify(corpo) : undefined })
  } catch {
    throw new ApiError(0, { codigo: 'rede', mensagem: 'Sem conexão com o servidor. Verifique sua internet e tente de novo.' })
  }
  if (resposta.status === 204) return null

  let dados = null
  try {
    dados = await resposta.json()
  } catch {
    /* corpo vazio ou não JSON */
  }
  if (!resposta.ok) {
    if (resposta.status === 401 && auth && token) aoExpirarSessao.chamar()
    throw new ApiError(resposta.status, dados?.erro)
  }
  return dados
}

// Mapeia detalhes de erro da API para { campo: mensagem } (para mostrar embaixo de cada campo).
export function errosPorCampo(erro) {
  const mapa = {}
  for (const d of erro?.detalhes || []) {
    if (d.campo && !mapa[d.campo]) mapa[d.campo] = d.como_corrigir ? `${d.regra}: ${d.como_corrigir}` : d.regra
  }
  return mapa
}
