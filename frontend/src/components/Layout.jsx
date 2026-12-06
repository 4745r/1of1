import { useEffect, useRef } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Header from './Header'

export default function Layout() {
  const { pathname } = useLocation()
  const home = pathname === '/'
  const comFundo = home || pathname === '/entrar'

  // Ao trocar de tela, volta ao topo e leva o foco para o conteúdo (teclado e leitor de tela).
  // Na primeira carga não mexe no foco: o primeiro Tab deve cair no link "Pular para o conteúdo".
  const primeira = useRef(true)
  useEffect(() => {
    if (primeira.current) {
      primeira.current = false
      return
    }
    window.scrollTo(0, 0)
    document.getElementById('conteudo')?.focus({ preventScroll: true })
  }, [pathname])

  return (
    <div className={`app${comFundo ? ' app--fundo' : ''}${home ? ' app--home' : ''}`}>
      <a className="pular" href="#conteudo">
        Pular para o conteúdo
      </a>
      <Header home={home} />
      <main id="conteudo" tabIndex={-1} className="conteudo">
        <Outlet />
      </main>
    </div>
  )
}
