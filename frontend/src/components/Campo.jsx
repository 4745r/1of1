// Campo de formulário com rótulo sempre visível e erro ligado ao campo (leitor de tela).
export default function Campo({ id, rotulo, erro, ajuda, tipo = 'text', area = false, children, ...resto }) {
  const idErro = `${id}-erro`
  const idAjuda = `${id}-ajuda`
  const descricao = [erro && idErro, ajuda && idAjuda].filter(Boolean).join(' ') || undefined
  const props = { id, className: 'campo__entrada', 'aria-invalid': erro ? 'true' : undefined, 'aria-describedby': descricao, ...resto }
  return (
    <div className="campo">
      <label className="campo__rotulo" htmlFor={id}>
        {rotulo}
      </label>
      {children ? (
        <select {...props}>{children}</select>
      ) : area ? (
        <textarea rows={4} {...props} />
      ) : (
        <input type={tipo} {...props} />
      )}
      {ajuda && (
        <p className="campo__ajuda" id={idAjuda}>
          {ajuda}
        </p>
      )}
      {erro && (
        <p className="campo__erro" id={idErro} role="alert">
          {erro}
        </p>
      )}
    </div>
  )
}
