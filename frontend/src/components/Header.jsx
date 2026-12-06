import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import MenuOverlay from './MenuOverlay'

export default function Header({ home = false }) {
  const [menuAberto, setMenuAberto] = useState(false)
  const { usuario } = useAuth()
  const { quantidadeTotal } = useCart()
  const Logo = home ? 'h1' : 'p'
  return (
    <>
      <header className={`cabecalho${home ? ' cabecalho--home' : ''}`}>
        <div className="cabecalho__esquerda">
          <button type="button" className="menu-botao" aria-label="Abrir menu" aria-haspopup="dialog" aria-expanded={menuAberto} title="MENU" onClick={() => setMenuAberto(true)}>
            <span aria-hidden="true">*/*</span>
          </button>
        </div>
        <Logo className="logo">
          <Link to="/" aria-label="1/1, página inicial">
            1/1
          </Link>
        </Logo>
        <nav className="cabecalho__direita" aria-label="Conta e sacola">
          {!usuario && (
            <>
              <Link to="/entrar">LOGIN</Link>
              <span aria-hidden="true">/</span>
            </>
          )}
          <Link to="/sacola" aria-label={`Sacola, ${quantidadeTotal} ${quantidadeTotal === 1 ? 'peça' : 'peças'}`}>
            BAG {quantidadeTotal}
          </Link>
        </nav>
      </header>
      <MenuOverlay aberto={menuAberto} aoFechar={() => setMenuAberto(false)} />
    </>
  )
}
