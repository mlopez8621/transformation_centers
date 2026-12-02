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

/** Día (AAAA-MM-DD) en Bogotá de un instante; sin argumento, hoy. */
export function diaEnBogota(iso?: string) {
  return (iso ? new Date(iso) : new Date()).toLocaleDateString('en-CA', { timeZone: ZONA_HORARIA })
}

export function sumarDias(dia: string, dias: number) {
  const fecha = new Date(`${dia}T12:00:00Z`)
  fecha.setUTCDate(fecha.getUTCDate() + dias)
  return fecha.toISOString().slice(0, 10)
}

/** Lunes de la semana del día. */
export function inicioDeSemana(dia: string) {
  const domingoEsCero = new Date(`${dia}T12:00:00Z`).getUTCDay()
  return sumarDias(dia, -((domingoEsCero + 6) % 7))
}

/** Hora HH:MM en Bogotá, como la usa un campo `time`. */
export function horaMinutos(iso: string) {
  return new Date(iso).toLocaleTimeString('en-GB', { timeZone: ZONA_HORARIA, hour: '2-digit', minute: '2-digit', hour12: false })
}

/** Instante ISO de un día y una hora (HH:MM) de Bogotá, que no cambia de horario en el año. */
export function instanteEnBogota(dia: string, horaMinutos: string) {
  return `${dia}T${horaMinutos}:00-05:00`
}

export function pesos(valor: number) {
  return valor.toLocaleString(LOCALE, { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })
}
