import { Link, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import RotaProtegida from './components/RotaProtegida'
import AdminLayout from './pages/admin/AdminLayout'
import AdminCategorias from './pages/admin/AdminCategorias'
import AdminPedidos from './pages/admin/AdminPedidos'
import AdminProdutos from './pages/admin/AdminProdutos'
import Confirmacao from './pages/Confirmacao'
import Home from './pages/Home'
import Login from './pages/Login'
import MeusPedidos from './pages/MeusPedidos'
import Perfil from './pages/Perfil'
import Produto from './pages/Produto'
import Sacola from './pages/Sacola'
import Shop from './pages/Shop'
import { useTituloDaPagina } from './hooks'

function NaoEncontrada() {
  useTituloDaPagina('Página não encontrada')
  return (
    <div className="estado">
      <h1 className="titulo-pagina">PÁGINA NÃO ENCONTRADA</h1>
      <Link className="botao botao--contorno" to="/shop">
        IR PARA O SHOP
      </Link>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="shop" element={<Shop />} />
        <Route path="produto/:id" element={<Produto />} />
        <Route path="sacola" element={<Sacola />} />
        <Route path="entrar" element={<Login />} />
        <Route path="pedido/:id" element={<RotaProtegida><Confirmacao /></RotaProtegida>} />
        <Route path="meus-pedidos" element={<RotaProtegida><MeusPedidos /></RotaProtegida>} />
        <Route path="perfil" element={<RotaProtegida><Perfil /></RotaProtegida>} />
        <Route path="admin" element={<RotaProtegida admin><AdminLayout /></RotaProtegida>}>
          <Route index element={<AdminProdutos />} />
          <Route path="produtos" element={<AdminProdutos />} />
          <Route path="categorias" element={<AdminCategorias />} />
          <Route path="pedidos" element={<AdminPedidos />} />
        </Route>
        <Route path="*" element={<NaoEncontrada />} />
      </Route>
    </Routes>
  )
}
