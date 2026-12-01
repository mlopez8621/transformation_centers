'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, MOTIVOS, Nivel, NIVELES, Prospecto, Tenant } from '@/lib/api'
import { auth } from '@/lib/auth'
import { fecha, fechaHora } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'
import LlamadasInvitacion from '@/components/LlamadasInvitacion'

export default function CenterProspectos() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const esAdmin = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )

  const [center, setCenter] = useState<Tenant | null>(null)
  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [prospectos, setProspectos] = useState<Prospecto[]>([])
  const [filtros, setFiltros] = useState({ nivel: '', sin_llamar: false, q: '' })
  const [abierto, setAbierto] = useState<number | string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const buscar = async (actuales = filtros) => setProspectos(await api.getProspectos(slug, actuales))

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [tenants, cursos] = await Promise.all([api.getTenants(), api.getCourses(slug), buscar()])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
      setEdiciones(cursos)
    }
    cargar()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  const aplicar = (cambios: Partial<typeof filtros>) => {
    const nuevos = { ...filtros, ...cambios }
    setFiltros(nuevos)
    buscar(nuevos).catch(err => setError(err instanceof Error ? err.message : 'No se pudo filtrar'))
  }

  const handleBuscar = (event: FormEvent) => {
    event.preventDefault()
    aplicar({})
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando prospectos...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex items-center space-x-4">
          <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Prospectos</h1>
            <p className="text-gray-600">{center.name} · personas para invitar al próximo entrenamiento</p>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <p className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        <div className="mb-6 flex flex-wrap items-center gap-4">
          <form onSubmit={handleBuscar} className="flex gap-2">
            <input value={filtros.q} onChange={e => setFiltros({ ...filtros, q: e.target.value })} placeholder="Nombre, correo o celular" className="rounded-md border border-gray-300 px-3 py-2 text-sm" />
            <button type="submit" className="bg-gray-800 text-white px-3 py-2 rounded-md text-sm hover:bg-gray-900">Buscar</button>
          </form>
          <label className="text-sm text-gray-700 flex items-center gap-2">Invitar a
            <select value={filtros.nivel} onChange={e => aplicar({ nivel: e.target.value })} className="rounded-md border border-gray-300 px-3 py-2 text-sm">
              <option value="">Cualquier nivel</option>
              {Object.entries(NIVELES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          <label className="text-sm text-gray-700 flex items-center gap-2">
            <input type="checkbox" checked={filtros.sin_llamar} onChange={e => aplicar({ sin_llamar: e.target.checked })} />
            Solo sin llamar
          </label>
          <span className="text-sm text-gray-500">{prospectos.length} prospectos</span>
        </div>

        {prospectos.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-6 text-gray-500">No hay prospectos con estos filtros.</div>
        ) : (
          <div className="bg-white rounded-lg shadow divide-y">
            {prospectos.map(prospecto => (
              <div key={prospecto.persona} className="px-6 py-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <button type="button" onClick={() => router.push(`/center/${slug}/personas?id=${prospecto.persona}`)} className="font-medium text-gray-900 hover:text-amber-700 hover:underline">
                      {prospecto.nombre}
                    </button>
                    <p className="text-sm text-gray-600">
                      {prospecto.celular ? <a href={`tel:${prospecto.celular}`} className="hover:underline">{prospecto.celular}</a> : 'Sin celular'}
                      <span className="text-gray-400"> · {prospecto.email}</span>
                    </p>
                    <p className="text-sm text-gray-500">
                      {prospecto.motivo && MOTIVOS[prospecto.motivo]}
                      {prospecto.ultima && ` · último: ${prospecto.ultima.course_name} (terminó ${fecha(prospecto.ultima.end_date)})`}
                    </p>
                    {prospecto.inscripcion_sin_pago && (
                      <p className="text-xs text-red-600">Inscrita en {prospecto.inscripcion_sin_pago.course_name} sin pago</p>
                    )}
                  </div>
                  <div className="text-right text-sm space-y-1">
                    {prospecto.siguiente_nivel && (
                      <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-amber-100 text-amber-800">
                        Invitar a {NIVELES[prospecto.siguiente_nivel as Nivel]}
                      </span>
                    )}
                    <p className="text-gray-500">
                      {prospecto.ultima_llamada
                        ? `${prospecto.llamadas} llamada${prospecto.llamadas === 1 ? '' : 's'} · última ${fechaHora(prospecto.ultima_llamada.fecha)}: ${prospecto.ultima_llamada.resultado_nombre}`
                        : 'Sin llamar'}
                    </p>
                    <button type="button" onClick={() => setAbierto(abierto === prospecto.persona ? null : prospecto.persona)} className="text-amber-700 hover:underline">
                      {abierto === prospecto.persona ? 'Cerrar' : 'Llamadas'}
                    </button>
                  </div>
                </div>
                {abierto === prospecto.persona && (
                  <div className="mt-4 rounded-md bg-gray-50 p-4">
                    <LlamadasInvitacion
                      centro={slug}
                      persona={prospecto.persona}
                      ediciones={ediciones}
                      usuarioEmail={sesion?.usuario.email}
                      puedeEliminarTodas={esAdmin}
                      onCambio={() => buscar()}
                    />
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
