'use client'

import { FormEvent, useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, AspectoRueda } from '@/lib/api'
import { useSesionRequerida } from '@/lib/useSesion'

export default function CenterAspectosRueda() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ['ADMIN_CENTRO'] })

  const [aspectos, setAspectos] = useState<AspectoRueda[]>([])
  const [nuevo, setNuevo] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const cargar = async () => setAspectos(await api.getAspectosRueda(slug))

  useEffect(() => {
    if (!slug || !sesion) return
    cargar().catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar los aspectos'))
  }, [slug, sesion])

  const ejecutar = async (accion: () => Promise<unknown>) => {
    setSaving(true)
    setError(null)
    try {
      await accion()
      await cargar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar')
    } finally {
      setSaving(false)
    }
  }

  const agregar = (event: FormEvent) => {
    event.preventDefault()
    const orden = Math.max(0, ...aspectos.map(a => a.orden)) + 1
    void ejecutar(async () => {
      await api.createAspectoRueda(slug, { nombre: nuevo, orden })
      setNuevo('')
    })
  }

  const renombrar = (aspecto: AspectoRueda) => {
    const nombre = window.prompt('Nuevo nombre del aspecto', aspecto.nombre)
    if (nombre && nombre !== aspecto.nombre) void ejecutar(() => api.updateAspectoRueda(slug, aspecto.id, { nombre }))
  }

  const mover = (indice: number, paso: number) => {
    const otro = aspectos[indice + paso]
    const actual = aspectos[indice]
    if (!otro) return
    void ejecutar(async () => {
      await api.updateAspectoRueda(slug, actual.id, { orden: otro.orden })
      await api.updateAspectoRueda(slug, otro.id, { orden: actual.orden === otro.orden ? actual.orden + paso : actual.orden })
    })
  }

  if (!sesion) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando...</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex items-center space-x-4">
          <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Aspectos de la rueda</h1>
            <p className="text-gray-600">Los ejes de la cometa y de la carta de logros</p>
          </div>
        </div>
      </header>
      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
        <p className="text-sm text-gray-600">
          Un aspecto que ya tiene puntajes no se borra: desactívalo y deja de pedirse en las nuevas puntuaciones.
        </p>
        <ul className="bg-white rounded-lg shadow divide-y">
          {aspectos.map((aspecto, indice) => (
            <li key={aspecto.id} className="px-6 py-3 flex items-center justify-between gap-4">
              <span className={aspecto.activo ? 'text-gray-900' : 'text-gray-400 line-through'}>{aspecto.nombre}</span>
              <div className="flex gap-3 text-sm">
                <button type="button" disabled={saving || indice === 0} onClick={() => mover(indice, -1)} className="text-gray-500 disabled:opacity-30">↑</button>
                <button type="button" disabled={saving || indice === aspectos.length - 1} onClick={() => mover(indice, 1)} className="text-gray-500 disabled:opacity-30">↓</button>
                <button type="button" disabled={saving} onClick={() => renombrar(aspecto)} className="text-indigo-700 hover:underline">Renombrar</button>
                <button type="button" disabled={saving} onClick={() => void ejecutar(() => api.updateAspectoRueda(slug, aspecto.id, { activo: !aspecto.activo }))} className="text-amber-700 hover:underline">
                  {aspecto.activo ? 'Desactivar' : 'Activar'}
                </button>
                <button type="button" disabled={saving} onClick={() => window.confirm(`¿Eliminar «${aspecto.nombre}»?`) && void ejecutar(() => api.deleteAspectoRueda(slug, aspecto.id))} className="text-red-600 hover:underline">Eliminar</button>
              </div>
            </li>
          ))}
        </ul>
        <form onSubmit={agregar} className="flex gap-3">
          <input required value={nuevo} onChange={e => setNuevo(e.target.value)} placeholder="Nuevo aspecto" className="flex-1 rounded-md border border-gray-300 px-3 py-2" />
          <button type="submit" disabled={saving} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60">Agregar</button>
        </form>
      </main>
    </div>
  )
}
