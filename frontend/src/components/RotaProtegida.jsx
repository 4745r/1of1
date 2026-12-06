import { Link, Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Carregando } from './Estados'

// Proteção no front só ajuda a navegação: quem de fato barra é a API (401/403).
export default function RotaProtegida({ admin = false, children }) {
  const { usuario, carregando, ehAdmin } = useAuth()
  const local = useLocation()
  if (carregando) return <Carregando />
  if (!usuario) return <Navigate to={`/entrar?proximo=${encodeURIComponent(local.pathname + local.search)}`} replace />
  if (admin && !ehAdmin) {
    return (
      <div className="estado">
        <h1 className="titulo-pagina">ACESSO RESTRITO</h1>
        <p>Esta área é exclusiva para administradores.</p>
        <Link className="botao botao--contorno" to="/shop">
          VOLTAR AO SHOP
        </Link>
      </div>
    )
  }
  return children
}
