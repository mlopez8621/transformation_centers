'use client'

import { useEffect, useState, FormEvent } from 'react'
import { api, CampoPieza, PIEZAS_AVANZADO, PiezasAvanzado as Piezas } from '@/lib/api'
import { fechaHora } from '@/lib/formato'

const VACIAS: Record<CampoPieza, string> = {
  contrato_empoderante: '', estiramiento: '', cancion_cuna: '', cancion_estiramiento: '',
}

interface Props {
  centro: string
  inscripcion: number | string
}

export default function PiezasAvanzado({ centro, inscripcion }: Readonly<Props>) {
  const [form, setForm] = useState(VACIAS)
  const [guardadas, setGuardadas] = useState<Piezas | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const mostrar = (piezas: Piezas | null) => {
    setGuardadas(piezas)
    setForm(piezas ? Object.fromEntries(PIEZAS_AVANZADO.map(([campo]) => [campo, piezas[campo]])) as Record<CampoPieza, string> : VACIAS)
  }

  useEffect(() => {
    api.getPiezas(centro, inscripcion)
      .then(lista => mostrar(lista[0] ?? null))
      .catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar las piezas'))
  }, [centro, inscripcion])

  const guardar = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    setAviso(null)
    try {
      mostrar(await api.guardarPiezas(centro, inscripcion, form))
      setAviso('Piezas guardadas.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron guardar las piezas')
    } finally {
      setSaving(false)
    }
  }

  const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

  return (
    <form onSubmit={guardar} className="space-y-3">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {aviso && <p className="rounded-md bg-green-50 px-3 py-2 text-sm text-green-700">{aviso}</p>}
      {PIEZAS_AVANZADO.map(([nombre, etiqueta]) => (
        <label key={nombre} className="block text-xs font-medium text-gray-700">{etiqueta}
          <textarea rows={3} value={form[nombre]} onChange={e => setForm({ ...form, [nombre]: e.target.value })} className={campo} />
        </label>
      ))}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button type="submit" disabled={saving} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60 text-sm">
          {saving ? 'Guardando...' : 'Guardar piezas'}
        </button>
        {guardadas && (
          <p className="text-xs text-gray-400">Última edición: {fechaHora(guardadas.updated_at)} · {guardadas.actualizado_por_nombre ?? '—'}</p>
        )}
      </div>
    </form>
  )
}
