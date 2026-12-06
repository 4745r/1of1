// Estados de tela que consome a API: carregando, erro e lista vazia.
export function Carregando({ texto = 'CARREGANDO…' }) {
  return (
    <p className="estado" role="status" aria-live="polite">
      {texto}
    </p>
  )
}

export function ErroBloco({ erro, aoTentar }) {
  return (
    <div className="estado estado--erro" role="alert">
      <p>{erro?.message || 'Algo deu errado.'}</p>
      {aoTentar && (
        <button type="button" className="botao botao--contorno" onClick={aoTentar}>
          TENTAR DE NOVO
        </button>
      )}
    </div>
  )
}

export function Vazio({ texto, children }) {
  return (
    <div className="estado">
      <p>{texto}</p>
      {children}
    </div>
  )
}
