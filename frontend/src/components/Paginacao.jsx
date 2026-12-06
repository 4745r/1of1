export default function Paginacao({ pagina, paginas, aoMudar }) {
  if (paginas <= 1) return null
  const inicio = Math.max(1, Math.min(pagina - 2, paginas - 4))
  const numeros = []
  for (let n = inicio; n <= Math.min(paginas, inicio + 4); n += 1) numeros.push(n)
  return (
    <nav className="paginacao" aria-label="Paginação">
      <button type="button" className="botao-texto" disabled={pagina <= 1} onClick={() => aoMudar(pagina - 1)}>
        ← ANTERIOR
      </button>
      <ul>
        {numeros.map((n) => (
          <li key={n}>
            <button
              type="button"
              className={`paginacao__numero${n === pagina ? ' paginacao__numero--atual' : ''}`}
              aria-current={n === pagina ? 'page' : undefined}
              aria-label={`Página ${n}`}
              onClick={() => aoMudar(n)}
            >
              {n}
            </button>
          </li>
        ))}
      </ul>
      <button type="button" className="botao-texto" disabled={pagina >= paginas} onClick={() => aoMudar(pagina + 1)}>
        PRÓXIMA →
      </button>
    </nav>
  )
}
