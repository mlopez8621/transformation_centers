'use client'

import { useEffect, useState, FormEvent } from 'react'
import { api, Enrollment, MEDIOS_PAGO, MedioPago, Pago } from '@/lib/api'
import { fechaHora, pesos } from '@/lib/formato'

interface Props {
  centro: string
  inscripcion: Enrollment
  puedeEliminar: boolean
  onCambio: () => Promise<void>
}

export default function PagosInscripcion({ centro, inscripcion, puedeEliminar, onCambio }: Readonly<Props>) {
  const [pagos, setPagos] = useState<Pago[]>([])
  const [form, setForm] = useState({ valor: inscripcion.saldo, medio: 'EFECTIVO' as MedioPago, fecha: '', nota: '' })
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const cargar = async () => setPagos(await api.getPagos(centro, inscripcion.id))

  useEffect(() => {
    cargar().catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar los pagos'))
  }, [inscripcion.id])

  useEffect(() => {
    setForm(actual => ({ ...actual, valor: inscripcion.saldo }))
  }, [inscripcion.saldo])

  const registrar = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await api.createPago(centro, {
        inscripcion: inscripcion.id,
        valor: Number(form.valor),
        medio: form.medio,
        nota: form.nota,
        ...(form.fecha ? { fecha: form.fecha } : {}),
      })
      setForm(actual => ({ ...actual, fecha: '', nota: '' }))
      await Promise.all([cargar(), onCambio()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo registrar el pago')
    } finally {
      setSaving(false)
    }
  }

  const eliminar = async (pago: Pago) => {
    if (!window.confirm(`¿Eliminar el pago de ${pesos(pago.valor)}?`)) return
    setError(null)
    try {
      await api.deletePago(centro, pago.id)
      await Promise.all([cargar(), onCambio()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar el pago')
    }
  }

  const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

  return (
    <div className="mt-3 rounded-md bg-gray-50 p-4 space-y-4">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

      {pagos.length === 0 ? (
        <p className="text-sm text-gray-500">Sin pagos registrados.</p>
      ) : (
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase text-gray-500">
            <tr>
              <th className="py-1">Fecha</th>
              <th className="py-1">Medio</th>
              <th className="py-1 text-right">Valor</th>
              <th className="py-1">Registró</th>
              {puedeEliminar && <th />}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {pagos.map(pago => (
              <tr key={pago.id}>
                <td className="py-1">{fechaHora(pago.fecha)}</td>
                <td className="py-1">{pago.medio_nombre}{pago.nota && <span className="text-gray-400"> · {pago.nota}</span>}</td>
                <td className="py-1 text-right">{pesos(pago.valor)}</td>
                <td className="py-1 text-gray-500">{pago.registrado_por ?? '—'}</td>
                {puedeEliminar && (
                  <td className="py-1 text-right">
                    <button type="button" onClick={() => void eliminar(pago)} className="text-red-600 hover:underline">Eliminar</button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {inscripcion.saldo > 0 ? (
        <form onSubmit={registrar} className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
          <label className="block text-xs font-medium text-gray-700">Valor
            <input required type="number" min={1} max={inscripcion.saldo} value={form.valor} onChange={e => setForm({ ...form, valor: Number(e.target.value) })} className={campo} />
          </label>
          <label className="block text-xs font-medium text-gray-700">Medio
            <select value={form.medio} onChange={e => setForm({ ...form, medio: e.target.value as MedioPago })} className={campo}>
              {Object.entries(MEDIOS_PAGO).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          <label className="block text-xs font-medium text-gray-700">Fecha y hora (si no fue ahora)
            <input type="datetime-local" value={form.fecha} onChange={e => setForm({ ...form, fecha: e.target.value })} className={campo} />
          </label>
          <label className="block text-xs font-medium text-gray-700">Nota
            <input value={form.nota} onChange={e => setForm({ ...form, nota: e.target.value })} placeholder="Ej: voucher 123" className={campo} />
          </label>
          <button type="submit" disabled={saving} className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 disabled:opacity-60 text-sm">
            {saving ? 'Registrando...' : 'Registrar pago'}
          </button>
        </form>
      ) : (
        <p className="text-sm text-green-700">{inscripcion.valor > 0 ? 'La inscripción está paga.' : 'La inscripción no tiene valor definido.'}</p>
      )}
    </div>
  )
}
