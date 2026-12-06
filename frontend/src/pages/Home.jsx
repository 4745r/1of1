import { useTituloDaPagina } from '../hooks'

// Home propositalmente vazia: só o fundo e o logo (no cabeçalho). Menu pelo ícone */*.
export default function Home() {
  useTituloDaPagina('')
  return <div className="home-vazia" />
}
