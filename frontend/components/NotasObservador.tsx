'use client'

import { useEffect, useState, FormEvent } from 'react'
import { api, NotaObservador, TIPOS_NOTA, TipoNota } from '@/lib/api'
import { fechaHora } from '@/lib/formato'

interface Props {
  centro: string
  filtro: { inscripcion?: number | string; persona?: number | string }
  /** Inscripciones en las que se puede anotar; con más de una, se elige la edición. */
  inscripciones: { id: number | string; course_name: string }[]
  usuarioId?: number
  puedeEliminarTodas: boolean
  onCambio?: () => Promise<void> | void
}

export default function NotasObservador({
  centro, filtro, inscripciones, usuarioId, puedeEliminarTodas, onCambio,
}: Readonly<Props>) {
  const [notas, setNotas] = useState<NotaObservador[]>([])
  const emptyForm = { tipo: 'OBSERVACION' as TipoNota, texto: '', inscripcion: String(inscripciones[0]?.id ?? '') }
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const cargar = async () => setNotas(await api.getNotas(centro, filtro))

  useEffect(() => {
    cargar().catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar las notas'))
  }, [filtro.inscripcion, filtro.persona])

  const anotar = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await api.createNota(centro, { inscripcion: form.inscripcion, tipo: form.tipo, texto: form.texto })
      setForm({ ...emptyForm, inscripcion: form.inscripcion })
      await cargar()
      await onCambio?.()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar la nota')
    } finally {
      setSaving(false)
    }
  }

  const eliminar = async (nota: NotaObservador) => {
    if (!window.confirm('¿Eliminar esta nota?')) return
    setError(null)
    try {
      await api.deleteNota(centro, nota.id)
      await cargar()
      await onCambio?.()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar la nota')
    }
  }

  const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

  return (
    <div className="space-y-4">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

      {inscripciones.length > 0 && (
        <form onSubmit={anotar} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs font-medium text-gray-700">Tipo
              <select value={form.tipo} onChange={e => setForm({ ...form, tipo: e.target.value as TipoNota })} className={campo}>
                {Object.entries(TIPOS_NOTA).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            {inscripciones.length > 1 && (
              <label className="block text-xs font-medium text-gray-700">Edición
                <select value={form.inscripcion} onChange={e => setForm({ ...form, inscripcion: e.target.value })} className={campo}>
                  {inscripciones.map(i => <option key={i.id} value={String(i.id)}>{i.course_name}</option>)}
                </select>
              </label>
            )}
          </div>
          <label className="block text-xs font-medium text-gray-700">Qué observaste
            <textarea required rows={2} value={form.texto} onChange={e => setForm({ ...form, texto: e.target.value })} className={campo} />
          </label>
          <button type="submit" disabled={saving} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60 text-sm">
            {saving ? 'Guardando...' : 'Guardar nota'}
          </button>
        </form>
      )}

      {notas.length === 0 ? (
        <p className="text-sm text-gray-500">Sin notas todavía.</p>
      ) : (
        <ul className="divide-y divide-gray-200 text-sm">
          {notas.map(nota => (
            <li key={nota.id} className="py-2 flex justify-between gap-4">
              <div>
                <p>
                  <span className={nota.tipo === 'FALTA' ? 'font-medium text-red-700' : 'font-medium'}>{nota.tipo_nombre}</span>
                  <span className="text-gray-500"> · {nota.course_name}</span>
                </p>
                <p className="text-gray-700 whitespace-pre-line">{nota.texto}</p>
                <p className="text-xs text-gray-400">{fechaHora(nota.created_at)} · {nota.autor_nombre ?? '—'}</p>
              </div>
              {(puedeEliminarTodas || nota.autor === usuarioId) && (
                <button type="button" onClick={() => void eliminar(nota)} className="text-xs text-red-600 hover:underline">Eliminar</button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
