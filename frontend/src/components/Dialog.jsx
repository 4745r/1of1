import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'

const FOCAVEIS = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

// Janela por cima da página: Esc fecha, o foco fica preso dentro e volta ao botão que abriu.
export default function Dialog({ aberto, aoFechar, titulo, variante = 'painel', children, tituloVisivel = true }) {
  const caixa = useRef(null)

  useEffect(() => {
    if (!aberto) return undefined
    const anterior = document.activeElement
    document.body.style.overflow = 'hidden'
    const primeiro = caixa.current?.querySelector('[data-foco-inicial]') || caixa.current?.querySelector(FOCAVEIS)
    primeiro?.focus()

    function teclado(e) {
      if (e.key === 'Escape') {
        e.stopPropagation()
        aoFechar()
      }
      if (e.key !== 'Tab' || !caixa.current) return
      const itens = [...caixa.current.querySelectorAll(FOCAVEIS)]
      if (!itens.length) return
      const inicio = itens[0]
      const fim = itens[itens.length - 1]
      if (e.shiftKey && document.activeElement === inicio) {
        e.preventDefault()
        fim.focus()
      } else if (!e.shiftKey && document.activeElement === fim) {
        e.preventDefault()
        inicio.focus()
      }
    }
    document.addEventListener('keydown', teclado)
    return () => {
      document.removeEventListener('keydown', teclado)
      document.body.style.overflow = ''
      anterior?.focus?.()
    }
  }, [aberto, aoFechar])

  if (!aberto) return null
  return createPortal(
    <div className={`dialog dialog--${variante}`} onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <div className="dialog__caixa" role="dialog" aria-modal="true" aria-label={titulo} ref={caixa}>
        {tituloVisivel && variante === 'painel' && (
          <div className="dialog__topo">
            <h2 className="dialog__titulo">{titulo}</h2>
            <button type="button" className="botao-texto" onClick={aoFechar}>
              FECHAR
            </button>
          </div>
        )}
        {children}
      </div>
    </div>,
    document.body,
  )
}
