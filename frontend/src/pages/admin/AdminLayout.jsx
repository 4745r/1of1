import { NavLink, Outlet } from 'react-router-dom'
import { useTituloDaPagina } from '../../hooks'

export default function AdminLayout() {
  useTituloDaPagina('Admin')
  return (
    <div className="pagina pagina--larga">
      <h1 className="titulo-pagina">ADMIN</h1>
      <nav className="abas abas--linha" aria-label="Seções do admin">
        <NavLink to="/admin/produtos" className="aba">PRODUTOS</NavLink>
        <NavLink to="/admin/categorias" className="aba">CATEGORIAS</NavLink>
        <NavLink to="/admin/pedidos" className="aba">PEDIDOS</NavLink>
      </nav>
      <Outlet />
    </div>
  )
}
