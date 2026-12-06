import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import Dialog from './Dialog'

export default function MenuOverlay({ aberto, aoFechar }) {
  const { usuario, ehAdmin } = useAuth()
  const { quantidadeTotal } = useCart()
  return (
    <Dialog aberto={aberto} aoFechar={aoFechar} titulo="Menu principal" variante="menu">
      <div className="cabecalho cabecalho--menu">
        <div className="cabecalho__esquerda">
          <button type="button" className="menu-botao" aria-label="Fechar menu" title="FECHAR" onClick={aoFechar}>
            <span aria-hidden="true">*/*</span>
          </button>
        </div>
        <p className="logo">
          <Link to="/" onClick={aoFechar} aria-label="1/1, página inicial">
            1/1
          </Link>
        </p>
        <nav className="cabecalho__direita" aria-label="Sacola">
          <Link to="/sacola" onClick={aoFechar}>
            BAG {quantidadeTotal}
          </Link>
        </nav>
      </div>
      <nav aria-label="Menu principal">
        <ul className="menu-lista">
          <li>
            <Link to="/shop" onClick={aoFechar}>
              SHOP
            </Link>
          </li>
          {!usuario && (
            <li>
              <Link to="/entrar" onClick={aoFechar}>
                LOGIN
              </Link>
            </li>
          )}
          {usuario && (
            <>
              <li>
                <Link to="/meus-pedidos" onClick={aoFechar}>
                  MEUS PEDIDOS
                </Link>
              </li>
              <li>
                <Link to="/perfil" onClick={aoFechar}>
                  PERFIL
                </Link>
              </li>
            </>
          )}
          {ehAdmin && (
            <li>
              <Link to="/admin" onClick={aoFechar}>
                ADMIN
              </Link>
            </li>
          )}
        </ul>
      </nav>
    </Dialog>
  )
}
