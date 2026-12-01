const LOCALE = 'es-CO'
const ZONA_HORARIA = 'America/Bogota'

export function fecha(iso: string) {
  return new Date(iso).toLocaleDateString(LOCALE, { timeZone: ZONA_HORARIA, dateStyle: 'medium' })
}

/** Fecha sin hora (AAAA-MM-DD), como los días de una edición. */
export function diaCalendario(iso: string) {
  return new Date(`${iso}T12:00:00-05:00`).toLocaleDateString(LOCALE, {
    timeZone: ZONA_HORARIA, weekday: 'long', day: 'numeric', month: 'long',
  })
}

export function hora(iso: string) {
  return new Date(iso).toLocaleTimeString(LOCALE, { timeZone: ZONA_HORARIA, timeStyle: 'short' })
}

export function fechaHora(iso: string) {
  return new Date(iso).toLocaleString(LOCALE, { timeZone: ZONA_HORARIA, dateStyle: 'medium', timeStyle: 'short' })
}

export function pesos(valor: number) {
  return valor.toLocaleString(LOCALE, { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })
}
