'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import CambiarClave from '@/components/CambiarClave'
import NotasObservador from '@/components/NotasObservador'
import PiezasAvanzado from '@/components/PiezasAvanzado'
import RuedaDeLaVida from '@/components/RuedaDeLaVida'
import { api, ESTADOS_PAGO, EstudianteGrupo, Tenant } from '@/lib/api'
import { auth, ROLES_GRUPO, ROLES_PANEL_CENTRO } from '@/lib/auth'
import { useSesionRequerida } from '@/lib/useSesion'

type Panel = 'notas' | 'rueda' | 'piezas'

const PANELES: [Panel, string][] = [['notas', 'Notas'], ['rueda', 'Rueda'], ['piezas', 'Piezas']]

const disponible = (panel: Panel, estudiante: EstudianteGrupo) => {
  if (panel === 'rueda') return Boolean(estudiante.persona)
  if (panel === 'piezas') return estudiante.nivel === 'AVANZADO'
  return true
}

export default function CenterMiGrupo() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ROLES_GRUPO })
  const veePanel = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ROLES_PANEL_CENTRO))
  )
  const esAdmin = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO'])))

  const [center, setCenter] = useState<Tenant | null>(null)
  const [estudiantes, setEstudiantes] = useState<EstudianteGrupo[]>([])
  const [edicion, setEdicion] = useState('')
  const [abierto, setAbierto] = useState<{ inscripcion: number | string; panel: Panel } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const cargarGrupo = async () => setEstudiantes(await api.getMiGrupo(slug))

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [tenants] = await Promise.all([api.getTenants(), cargarGrupo()])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
    }
    cargar()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar el grupo'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando grupo...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  const ediciones = Array.from(new Map(estudiantes.map(e => [String(e.course), e.course_name])).entries())
  const edicionActiva = edicion || ediciones[0]?.[0] || ''
  const visibles = estudiantes.filter(e => String(e.course) === edicionActiva)

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-4">
            {veePanel && (
              <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            )}
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Mi grupo</h1>
              <p className="text-gray-600">{center.name} · las personas que acompañas</p>
            </div>
          </div>
          <div className="flex gap-3">
            <button type="button" onClick={() => router.push(`/center/${slug}/mensajes`)} className="bg-indigo-50 text-indigo-700 px-4 py-2 rounded-md hover:bg-indigo-100">Mensajes</button>
            <button type="button" onClick={() => router.push(`/center/${slug}/llamadas`)} className="bg-indigo-50 text-indigo-700 px-4 py-2 rounded-md hover:bg-indigo-100">Llamadas</button>
            <button type="button" onClick={() => router.push(`/center/${slug}/llegada`)} className="bg-indigo-50 text-indigo-700 px-4 py-2 rounded-md hover:bg-indigo-100">Llegada</button>
            {estudiantes.some(e => e.nivel === 'PL') && (
              <button type="button" onClick={() => router.push(`/center/${slug}/legados`)} className="bg-indigo-50 text-indigo-700 px-4 py-2 rounded-md hover:bg-indigo-100">Legados</button>
            )}
            {!veePanel && (
              <button type="button" onClick={() => { auth.logout(); router.replace('/login') }} className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200">Salir</button>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        {ediciones.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-6 text-gray-600">Todavía no tienes estudiantes asignados.</div>
        ) : (
          <>
            {ediciones.length > 1 && (
              <label className="flex items-center gap-2 text-sm text-gray-700">Edición
                <select value={edicionActiva} onChange={e => setEdicion(e.target.value)} className="rounded-md border border-gray-300 px-3 py-2">
                  {ediciones.map(([id, nombre]) => <option key={id} value={id}>{nombre}</option>)}
                </select>
              </label>
            )}
            <p className="text-sm text-gray-500">{visibles.length} personas en {ediciones.find(([id]) => id === edicionActiva)?.[1]}</p>

            <ul className="bg-white rounded-lg shadow divide-y">
              {visibles.map(estudiante => (
                <li key={estudiante.inscripcion} className="px-6 py-4 space-y-3">
                  <div className="flex flex-wrap justify-between gap-4">
                    <div className="space-y-1">
                      <p className="font-medium text-gray-900">{estudiante.nombre}</p>
                      <p className="text-sm text-gray-600">
                        {ESTADOS_PAGO[estudiante.estado_pago]}
                        {estudiante.dias_cerrados > 0 && ` · faltó ${estudiante.dias_faltados} de ${estudiante.dias_cerrados} días`}
                      </p>
                      <p className="text-sm">
                        {estudiante.notas} notas
                        {estudiante.faltas > 0 && <span className="text-red-700"> · {estudiante.faltas} faltas</span>}
                      </p>
                    </div>
                    <div className="text-sm text-right space-y-1">
                      {estudiante.celular && <p><a href={`tel:${estudiante.celular}`} className="text-indigo-700 hover:underline">{estudiante.celular}</a></p>}
                      {estudiante.angel_celular && (
                        <p className="text-gray-600">Ángel {estudiante.angel_nombre}: <a href={`tel:${estudiante.angel_celular}`} className="text-indigo-700 hover:underline">{estudiante.angel_celular}</a></p>
                      )}
                      <div className="space-x-3">
                        {PANELES.filter(([panel]) => disponible(panel, estudiante)).map(([panel, etiqueta]) => {
                          const activo = abierto?.inscripcion === estudiante.inscripcion && abierto.panel === panel
                          return (
                            <button key={panel} type="button" onClick={() => setAbierto(activo ? null : { inscripcion: estudiante.inscripcion, panel })} className="text-indigo-700 hover:underline">
                              {activo ? `Cerrar ${etiqueta.toLowerCase()}` : etiqueta}
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  </div>
                  {abierto?.inscripcion === estudiante.inscripcion && abierto.panel === 'rueda' && estudiante.persona && (
                    <div className="rounded-md bg-gray-50 p-4">
                      <RuedaDeLaVida centro={slug} persona={estudiante.persona} />
                    </div>
                  )}
                  {abierto?.inscripcion === estudiante.inscripcion && abierto.panel === 'piezas' && (
                    <div className="rounded-md bg-gray-50 p-4">
                      <PiezasAvanzado centro={slug} inscripcion={estudiante.inscripcion} />
                    </div>
                  )}
                  {abierto?.inscripcion === estudiante.inscripcion && abierto.panel === 'notas' && (
                    <div className="rounded-md bg-gray-50 p-4">
                      <NotasObservador
                        centro={slug}
                        filtro={{ inscripcion: estudiante.inscripcion }}
                        inscripciones={[{ id: estudiante.inscripcion, course_name: estudiante.course_name }]}
                        usuarioId={sesion?.usuario.id}
                        puedeEliminarTodas={esAdmin}
                        onCambio={cargarGrupo}
                      />
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}

        <section className="bg-white rounded-lg shadow p-4 max-w-md">
          <CambiarClave />
        </section>
      </main>
    </div>
  )
}
