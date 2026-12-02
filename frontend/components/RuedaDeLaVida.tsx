'use client'

import { FormEvent, useEffect, useState } from 'react'
import Cometa from '@/components/Cometa'
import { api, Rueda } from '@/lib/api'
import { fecha } from '@/lib/formato'

interface Props {
  centro: string
  /** Sin persona, es la rueda de quien consulta (el estudiante). */
  persona?: number | string
}

const COLOR_ACTUAL = '#4f46e5'
const COLOR_ANTERIOR = '#f59e0b'

export default function RuedaDeLaVida({ centro, persona }: Readonly<Props>) {
  const [rueda, setRueda] = useState<Rueda | null>(null)
  const [comparar, setComparar] = useState('')
  const [carta, setCarta] = useState<Record<string, string>>({})
  const [puntajes, setPuntajes] = useState<Record<string, number>>({})
  const [puntuando, setPuntuando] = useState(false)
  const [saving, setSaving] = useState(false)
  const [mensaje, setMensaje] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mostrar = (datos: Rueda) => {
    setRueda(datos)
    setCarta(Object.fromEntries(datos.carta.map(d => [String(d.aspecto), d.texto])))
    const ultima = datos.evaluaciones[0]?.puntajes ?? {}
    setPuntajes(Object.fromEntries(datos.aspectos.map(a => [String(a.id), ultima[String(a.id)] ?? 5])))
    setComparar(datos.evaluaciones[1] ? String(datos.evaluaciones[1].id) : '')
  }

  useEffect(() => {
    api.getRueda(centro, persona)
      .then(mostrar)
      .catch(err => setError(err instanceof Error ? err.message : 'No se pudo cargar la rueda'))
  }, [centro, persona])

  const guardar = async (accion: () => Promise<Rueda>, exito: string) => {
    setSaving(true)
    setError(null)
    setMensaje(null)
    try {
      mostrar(await accion())
      setMensaje(exito)
      setPuntuando(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar')
    } finally {
      setSaving(false)
    }
  }

  const guardarCarta = (event: FormEvent) => {
    event.preventDefault()
    if (!rueda) return
    const declaraciones = rueda.aspectos.map(a => ({ aspecto: a.id, texto: carta[String(a.id)] ?? '' }))
    void guardar(() => api.guardarCarta(centro, declaraciones, persona), 'Carta de logros guardada.')
  }

  const puntuar = (event: FormEvent) => {
    event.preventDefault()
    if (!rueda) return
    const valores = rueda.aspectos.map(a => ({ aspecto: a.id, valor: puntajes[String(a.id)] ?? 0 }))
    void guardar(() => api.puntuarRueda(centro, valores, persona), 'Puntaje guardado. La cometa se actualizó.')
  }

  if (error && !rueda) return <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>
  if (!rueda) return <p className="text-sm text-gray-500">Cargando rueda...</p>

  const [ultima] = rueda.evaluaciones
  const anterior = rueda.evaluaciones.find(e => String(e.id) === comparar)
  const series = [
    ...(ultima ? [{ etiqueta: `Actual (${fecha(ultima.fecha)})`, color: COLOR_ACTUAL, puntajes: ultima.puntajes }] : []),
    ...(anterior && anterior !== ultima ? [{ etiqueta: fecha(anterior.fecha), color: COLOR_ANTERIOR, puntajes: anterior.puntajes }] : []),
  ]
  const campo = 'mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm'

  return (
    <div className="space-y-6">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {mensaje && <p className="rounded-md bg-green-50 px-3 py-2 text-sm text-green-700">{mensaje}</p>}

      <section className="space-y-3">
        <h3 className="font-semibold text-gray-900">La cometa</h3>
        {ultima ? (
          <Cometa aspectos={rueda.aspectos} series={series} maximo={rueda.puntaje_maximo} />
        ) : (
          <p className="text-sm text-gray-500">Todavía no hay puntajes. Puntúa cada aspecto para dibujar la cometa.</p>
        )}
        {rueda.evaluaciones.length > 1 && (
          <label className="block text-sm text-gray-700">Comparar con
            <select value={comparar} onChange={e => setComparar(e.target.value)} className={campo}>
              <option value="">Solo la actual</option>
              {rueda.evaluaciones.slice(1).map(e => <option key={e.id} value={String(e.id)}>{fecha(e.fecha)}</option>)}
            </select>
          </label>
        )}
        {puntuando ? (
          <form onSubmit={puntuar} className="space-y-3 rounded-lg bg-gray-50 p-4">
            {rueda.aspectos.map(a => (
              <label key={a.id} className="block text-sm text-gray-700">
                <span className="flex justify-between"><span>{a.nombre}</span><strong>{puntajes[String(a.id)]}</strong></span>
                <input type="range" min={0} max={rueda.puntaje_maximo} value={puntajes[String(a.id)] ?? 0}
                  onChange={e => setPuntajes({ ...puntajes, [String(a.id)]: Number(e.target.value) })} className="w-full" />
              </label>
            ))}
            <div className="flex gap-3">
              <button type="submit" disabled={saving} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white disabled:opacity-60">Guardar puntaje</button>
              <button type="button" onClick={() => setPuntuando(false)} className="text-sm text-gray-600">Cancelar</button>
            </div>
          </form>
        ) : (
          <button type="button" onClick={() => setPuntuando(true)} className="rounded-lg bg-indigo-50 px-4 py-2 text-sm text-indigo-700">
            {ultima ? 'Volver a puntuar' : 'Puntuar'}
          </button>
        )}
      </section>

      <form onSubmit={guardarCarta} className="space-y-3">
        <h3 className="font-semibold text-gray-900">Carta de logros</h3>
        <p className="text-xs text-gray-500">Una declaración por cada aspecto de la vida.</p>
        {rueda.aspectos.map(a => (
          <label key={a.id} className="block text-sm font-medium text-gray-700">{a.nombre}
            <textarea rows={2} value={carta[String(a.id)] ?? ''} onChange={e => setCarta({ ...carta, [String(a.id)]: e.target.value })} className={campo} />
          </label>
        ))}
        <button type="submit" disabled={saving} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white disabled:opacity-60">
          {saving ? 'Guardando...' : 'Guardar carta'}
        </button>
      </form>
    </div>
  )
}
