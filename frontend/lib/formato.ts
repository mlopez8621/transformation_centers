const LOCALE = 'es-CO'
const ZONA_HORARIA = 'America/Bogota'

export function fecha(iso: string) {
  return new Date(iso).toLocaleDateString(LOCALE, { timeZone: ZONA_HORARIA, dateStyle: 'medium' })
}

export function fechaHora(iso: string) {
  return new Date(iso).toLocaleString(LOCALE, { timeZone: ZONA_HORARIA, dateStyle: 'medium', timeStyle: 'short' })
}

export function pesos(valor: number) {
  return valor.toLocaleString(LOCALE, { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })
}
