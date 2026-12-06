import { Link } from 'react-router-dom'
import { dinheiro } from '../format'
import { useFavoritos } from '../hooks'

function Coracao({ cheio }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill={cheio ? '#0a0a0a' : 'none'} stroke="#0a0a0a" strokeWidth="2" aria-hidden="true">
      <path d="M12 20.5s-8-4.9-8-11A4.5 4.5 0 0 1 12 6.8 4.5 4.5 0 0 1 20 9.5c0 6.1-8 11-8 11z" />
    </svg>
  )
}

export default function CardProduto({ produto, favoritos }) {
  const { id, nome, marca, imagem_url, preco_a_partir, tamanhos_disponiveis, esgotado, ultima_peca } = produto
  const favorito = favoritos.ehFavorito(id)
  return (
    <article className="card">
      <Link className={`card__foto${esgotado ? ' card__foto--esgotado' : ''}`} to={`/produto/${id}`} aria-label={`${nome}, ${marca}${esgotado ? ', esgotado' : ''}`}>
        {imagem_url ? <img src={imagem_url} alt={`${nome}, ${marca}`} loading="lazy" /> : <span className="card__sem-foto">SEM FOTO</span>}
        {ultima_peca && !esgotado && <span className="selo">ÚLTIMA PEÇA</span>}
        {esgotado && <span className="card__esgotado">ESGOTADO</span>}
      </Link>
      <div className="card__linha">
        <span className="card__marca">{marca}</span>
        <button
          type="button"
          className="card__coracao"
          aria-pressed={favorito}
          aria-label={`${favorito ? 'Remover dos favoritos' : 'Favoritar'}: ${nome}`}
          onClick={() => favoritos.alternar(id)}
        >
          <Coracao cheio={favorito} />
        </button>
      </div>
      <Link className="card__nome" to={`/produto/${id}`}>
        {nome}
      </Link>
      <p className="card__de">A PARTIR DE</p>
      <p className="card__preco">{dinheiro(preco_a_partir)}</p>
      {tamanhos_disponiveis.length > 0 && (
        <ul className="chips" aria-label="Tamanhos disponíveis">
          {tamanhos_disponiveis.map((t) => (
            <li className="chip" key={t}>
              {t}
            </li>
          ))}
        </ul>
      )}
    </article>
  )
}
