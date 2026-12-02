'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { AlertaDesercion, api, Course, Tenant, TIPOS_ALERTA, TipoAlerta } from '@/lib/api'
import { auth, ROLES_LLEGADA, ROLES_PANEL_CENTRO } from '@/lib/auth'
import { diaCalendario } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

const coloresTipo: Record<TipoAlerta, string> = {
  NO_VOLVIO: 'bg-red-100 text-red-800',
  NUNCA_LLEGO: 'bg-orange-100 text-orange-800',
  INTERMITENTE: 'bg-yellow-100 text-yellow-800',
}

export default function CenterAlertas() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ROLES_LLEGADA })
  const veePanel = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ROLES_PANEL_CENTRO))
  )

  const [center, setCenter] = useState<Tenant | null>(null)
  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [alertas, setAlertas] = useState<AlertaDesercion[]>([])
  const [filtros, setFiltros] = useState({ course: '', tipo: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const buscar = async (actuales = filtros) => setAlertas(await api.getAlertasDesercion(slug, actuales))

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

  const noContinuo = async (alerta: AlertaDesercion) => {
    if (!window.confirm(`¿Marcar que ${alerta.nombre} no continuó ${alerta.course_name}? Pasará a prospectos.`)) return
    setError(null)
    try {
      await api.updateEnrollment(slug, alerta.inscripcion, { status: 'dropped' })
      await buscar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo actualizar la inscripción')
    }
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando alertas...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(veePanel ? `/center/${slug}/dashboard` : `/center/${slug}/llegada`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Alertas de deserción</h1>
              <p className="text-gray-600">{center.name} · quienes faltaron a un día que ya pasó</p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        <div className="flex flex-wrap items-center gap-4 text-sm">
          <label className="flex items-center gap-2 text-gray-700">Edición
            <select value={filtros.course} onChange={e => aplicar({ course: e.target.value })} className="rounded-md border border-gray-300 px-3 py-2">
              <option value="">Último mes</option>
              {ediciones.map(e => <option key={e.id} value={String(e.id)}>{e.name}</option>)}
            </select>
          </label>
          <label className="flex items-center gap-2 text-gray-700">Tipo
            <select value={filtros.tipo} onChange={e => aplicar({ tipo: e.target.value })} className="rounded-md border border-gray-300 px-3 py-2">
              <option value="">Todos</option>
              {Object.entries(TIPOS_ALERTA).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          <span className="text-gray-500">{alertas.length} alertas</span>
        </div>

        {alertas.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-6 text-green-700">Sin alertas: nadie ha faltado en los días ya cerrados.</div>
        ) : (
          <ul className="bg-white rounded-lg shadow divide-y">
            {alertas.map(alerta => (
              <li key={alerta.inscripcion} className="px-6 py-4 flex flex-wrap justify-between gap-4">
                <div className="space-y-1">
                  <p className="font-medium text-gray-900">
                    {alerta.nombre}
                    <span className={`ml-2 inline-flex px-2 py-0.5 text-xs font-semibold rounded-full ${coloresTipo[alerta.tipo]}`}>{TIPOS_ALERTA[alerta.tipo]}</span>
                  </p>
                  <p className="text-sm text-gray-600">
                    {alerta.course_name} · asistió {alerta.dias_asistidos} de {alerta.dias_totales} días
                    {alerta.ultimo_asistido && ` · vino por última vez el día ${alerta.ultimo_asistido.numero}`}
                  </p>
                  <p className="text-sm text-red-700">
                    Faltó: {alerta.faltados.map(d => `día ${d.numero} (${diaCalendario(d.fecha)})`).join(', ')}
                  </p>
                </div>
                <div className="text-sm text-right space-y-1">
                  {alerta.celular && <p>Persona: <a href={`tel:${alerta.celular}`} className="text-indigo-700 hover:underline">{alerta.celular}</a></p>}
                  {alerta.angel_celular && (
                    <p>Ángel {alerta.angel_nombre}: <a href={`tel:${alerta.angel_celular}`} className="text-indigo-700 hover:underline">{alerta.angel_celular}</a></p>
                  )}
                  {veePanel && (
                    <div className="space-x-3">
                      {alerta.persona && (
                        <button type="button" onClick={() => router.push(`/center/${slug}/personas?id=${alerta.persona}`)} className="text-gray-700 hover:underline">Ficha</button>
                      )}
                      <button type="button" onClick={() => void noContinuo(alerta)} className="text-amber-700 hover:underline">No continuó</button>
                    </div>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  )
}
