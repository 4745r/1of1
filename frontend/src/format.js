const moeda = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

// A API manda dinheiro como texto decimal ("1250.00"); só convertemos para EXIBIR.
export const dinheiro = (valor) => moeda.format(Number(valor))

export const numeroPedido = (id) => `#${String(id).padStart(4, '0')}`

export const dataCurta = (iso) => new Date(iso).toLocaleDateString('pt-BR')

export const STATUS = {
  aguardando_pagamento: 'AGUARDANDO PAGAMENTO',
  pago: 'PAGO',
  enviado: 'ENVIADO',
  entregue: 'ENTREGUE',
  cancelado: 'CANCELADO',
}
export const rotuloStatus = (s) => STATUS[s] || s.toUpperCase()

export const CONDICAO = { novo: 'NOVO', usado: 'USADO' }
