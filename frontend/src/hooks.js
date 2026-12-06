import { useCallback, useEffect, useState } from 'react'

// Favoritos ficam só neste navegador (localStorage): não há rota de favoritos na API.
const CHAVE = '1of1:favoritos'

export function useFavoritos() {
  const [ids, setIds] = useState(() => {
    try {
      return new Set(JSON.parse(localStorage.getItem(CHAVE) || '[]'))
    } catch {
      return new Set()
    }
  })
  useEffect(() => {
    localStorage.setItem(CHAVE, JSON.stringify([...ids]))
  }, [ids])
  const alternar = useCallback(
    (id) =>
      setIds((atual) => {
        const novo = new Set(atual)
        novo.has(id) ? novo.delete(id) : novo.add(id)
        return novo
      }),
    [],
  )
  return { ehFavorito: (id) => ids.has(id), alternar }
}

// Carrega dados da API com estados de carregamento e erro, e permite recarregar.
export function useApi(buscar, dependencias) {
  const [estado, setEstado] = useState({ dados: null, erro: null, carregando: true })
  const [tentativa, setTentativa] = useState(0)
  useEffect(() => {
    let ativo = true
    setEstado((e) => ({ ...e, carregando: true, erro: null }))
    buscar()
      .then((dados) => ativo && setEstado({ dados, erro: null, carregando: false }))
      .catch((erro) => ativo && setEstado({ dados: null, erro, carregando: false }))
    return () => {
      ativo = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...dependencias, tentativa])
  return { ...estado, recarregar: () => setTentativa((t) => t + 1) }
}

export function useTituloDaPagina(titulo) {
  useEffect(() => {
    document.title = titulo ? `${titulo} — 1/1` : '1/1'
  }, [titulo])
}
