'use client'

import { useEffect, useState, FormEvent } from 'react'
import { api, Course, LlamadaInvitacion, RESULTADOS_LLAMADA, ResultadoLlamada } from '@/lib/api'
import { fechaHora } from '@/lib/formato'

interface Props {
  centro: string
  persona: number | string
  ediciones: Course[]
  usuarioEmail?: string
  puedeEliminarTodas: boolean
  onCambio?: () => Promise<void> | void
}

const emptyForm = { resultado: 'NO_CONTESTA' as ResultadoLlamada, edicion_invitada: '', fecha: '', nota: '' }

export default function LlamadasInvitacion({
  centro, persona, ediciones, usuarioEmail, puedeEliminarTodas, onCambio,
}: Readonly<Props>) {
  const [llamadas, setLlamadas] = useState<LlamadaInvitacion[]>([])
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const cargar = async () => setLlamadas(await api.getLlamadasInvitacion(centro, persona))

  useEffect(() => {
    cargar().catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar las llamadas'))
  }, [persona])

  const anotar = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await api.createLlamadaInvitacion(centro, {
        persona,
        resultado: form.resultado,
        edicion_invitada: form.edicion_invitada || null,
        nota: form.nota,
        ...(form.fecha ? { fecha: form.fecha } : {}),
      })
      setForm(emptyForm)
      await cargar()
      await onCambio?.()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo anotar la llamada')
    } finally {
      setSaving(false)
    }
  }

  const eliminar = async (llamada: LlamadaInvitacion) => {
    if (!window.confirm('¿Eliminar esta llamada?')) return
    setError(null)
    try {
      await api.deleteLlamadaInvitacion(centro, llamada.id)
      await cargar()
      await onCambio?.()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar la llamada')
    }
  }

  const proximas = ediciones.filter(edicion => new Date(edicion.start_date) > new Date())
  const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

  return (
    <div className="space-y-4">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

      <form onSubmit={anotar} className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
        <label className="block text-xs font-medium text-gray-700">Resultado
          <select value={form.resultado} onChange={e => setForm({ ...form, resultado: e.target.value as ResultadoLlamada })} className={campo}>
            {Object.entries(RESULTADOS_LLAMADA).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label className="block text-xs font-medium text-gray-700">Invitada a
          <select value={form.edicion_invitada} onChange={e => setForm({ ...form, edicion_invitada: e.target.value })} className={campo}>
            <option value="">—</option>
            {proximas.map(edicion => <option key={edicion.id} value={String(edicion.id)}>{edicion.name}</option>)}
          </select>
        </label>
        <label className="block text-xs font-medium text-gray-700">Fecha (si no fue ahora)
          <input type="datetime-local" value={form.fecha} onChange={e => setForm({ ...form, fecha: e.target.value })} className={campo} />
        </label>
        <label className="block text-xs font-medium text-gray-700">Nota
          <input value={form.nota} onChange={e => setForm({ ...form, nota: e.target.value })} className={campo} />
        </label>
        <button type="submit" disabled={saving} className="bg-amber-600 text-white px-4 py-2 rounded-md hover:bg-amber-700 disabled:opacity-60 text-sm">
          {saving ? 'Anotando...' : 'Anotar llamada'}
        </button>
      </form>

      {llamadas.length === 0 ? (
        <p className="text-sm text-gray-500">Todavía no se le ha llamado.</p>
      ) : (
        <ul className="divide-y divide-gray-200 text-sm">
          {llamadas.map(llamada => (
            <li key={llamada.id} className="py-2 flex justify-between gap-4">
              <div>
                <p>
                  <span className="font-medium">{llamada.resultado_nombre}</span>
                  {llamada.edicion_invitada_nombre && <span className="text-gray-500"> · invitada a {llamada.edicion_invitada_nombre}</span>}
                </p>
                {llamada.nota && <p className="text-gray-600">{llamada.nota}</p>}
                <p className="text-xs text-gray-400">{fechaHora(llamada.fecha)} · {llamada.registrado_por ?? '—'}</p>
              </div>
              {(puedeEliminarTodas || llamada.registrado_por === usuarioEmail) && (
                <button type="button" onClick={() => void eliminar(llamada)} className="text-xs text-red-600 hover:underline">Eliminar</button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
