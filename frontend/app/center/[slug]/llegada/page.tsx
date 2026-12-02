'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, DiaEdicion, ESTADOS_PAGO, FilaLlegada, MomentoLlegada, Planilla, Tenant } from '@/lib/api'
import { auth, ROLES_ACOMPANANTE, ROLES_LLEGADA, ROLES_PANEL_CENTRO } from '@/lib/auth'
import { diaCalendario, hora } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

const hoy = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Bogota' })

export default function CenterLlegada() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ROLES_LLEGADA })
  const esAdmin = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )
  const veePanel = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ROLES_PANEL_CENTRO))
  )
  const esStaff = Boolean(sesion && auth.tieneRol(sesion, slug, ROLES_ACOMPANANTE))

  const [center, setCenter] = useState<Tenant | null>(null)
  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [edicion, setEdicion] = useState('')
  const [dias, setDias] = useState<DiaEdicion[]>([])
  const [dia, setDia] = useState<DiaEdicion | null>(null)
  const [planilla, setPlanilla] = useState<Planilla | null>(null)
  const [texto, setTexto] = useState('')
  const [nuevaFecha, setNuevaFecha] = useState('')
  const [ocupado, setOcupado] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const mostrarError = (err: unknown, porDefecto: string) => setError(err instanceof Error ? err.message : porDefecto)

  const abrirDia = async (elegido: DiaEdicion | null) => {
    setDia(elegido)
    setPlanilla(elegido ? await api.getPlanilla(slug, elegido.id) : null)
  }

  const cargarDias = async (curso: string) => {
    const lista = curso ? await api.getDias(slug, curso) : []
    setDias(lista)
    await abrirDia(lista.find(d => d.fecha === hoy()) ?? lista[0] ?? null)
  }

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [tenants, cursos] = await Promise.all([api.getTenants(), api.getCourses(slug)])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
      setEdiciones(cursos)
      const enCurso = cursos.find(c => new Date(c.start_date) <= new Date() && new Date(c.end_date) >= new Date())
      const inicial = String((enCurso ?? cursos[0])?.id ?? '')
      setEdicion(inicial)
      await cargarDias(inicial)
    }
    cargar()
      .catch(err => mostrarError(err, 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  const elegirEdicion = (curso: string) => {
    setEdicion(curso)
    setError(null)
    cargarDias(curso).catch(err => mostrarError(err, 'No se pudieron cargar los días'))
  }

  const generar = async (fechas?: string[]) => {
    setError(null)
    try {
      const lista = await api.generarDias(slug, edicion, fechas)
      setDias(lista)
      if (!dia) await abrirDia(lista[0] ?? null)
      setNuevaFecha('')
    } catch (err) {
      mostrarError(err, 'No se pudieron crear los días')
    }
  }

  const agregarFecha = (event: FormEvent) => {
    event.preventDefault()
    if (nuevaFecha) void generar([nuevaFecha])
  }

  const borrarDia = async (elegido: DiaEdicion) => {
    if (!window.confirm(`¿Eliminar el día ${elegido.numero} (${diaCalendario(elegido.fecha)})?`)) return
    setError(null)
    try {
      await api.deleteDia(slug, elegido.id)
      await cargarDias(edicion)
    } catch (err) {
      mostrarError(err, 'No se pudo eliminar el día')
    }
  }

  const marcar = async (fila: FilaLlegada, momento: MomentoLlegada) => {
    if (!dia) return
    const presente = momento === 'oficina' ? !fila.llego_oficina : !fila.entro_sala
    setOcupado(`${fila.inscripcion}-${momento}`)
    setError(null)
    try {
      setPlanilla(await api.marcarLlegada(slug, dia.id, { inscripcion: fila.inscripcion, momento, presente }))
    } catch (err) {
      mostrarError(err, 'No se pudo marcar la llegada')
    } finally {
      setOcupado(null)
    }
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando llegada...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  const visibles = (planilla?.personas ?? []).filter(f => f.nombre.toLowerCase().includes(texto.trim().toLowerCase()))
  const edicionActual = ediciones.find(e => String(e.id) === edicion)

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            {veePanel && (
              <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            )}
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Llegada del día</h1>
              <p className="text-gray-600">{center.name}</p>
            </div>
          </div>
          <div className="flex gap-3">
            {esStaff && (
              <button type="button" onClick={() => router.push(`/center/${slug}/mi-grupo`)} className="bg-indigo-50 text-indigo-700 px-4 py-2 rounded-md hover:bg-indigo-100">Mi grupo</button>
            )}
            <button type="button" onClick={() => router.push(`/center/${slug}/alertas`)} className="bg-red-50 text-red-700 px-4 py-2 rounded-md hover:bg-red-100">Alertas de deserción</button>
            {!veePanel && (
              <button type="button" onClick={() => { auth.logout(); router.replace('/login') }} className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200">Salir</button>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        <section className="bg-white rounded-lg shadow p-4 space-y-4">
          <label className="block text-sm font-medium text-gray-700">Edición
            <select value={edicion} onChange={e => elegirEdicion(e.target.value)} className="mt-1 w-full md:w-96 rounded-md border border-gray-300 px-3 py-2">
              {ediciones.length === 0 && <option value="">No hay ediciones</option>}
              {ediciones.map(e => <option key={e.id} value={String(e.id)}>{e.name}</option>)}
            </select>
          </label>

          {dias.length === 0 ? (
            <div className="text-sm text-gray-600 space-y-2">
              <p>Esta edición todavía no tiene días.</p>
              {esAdmin && edicionActual && (
                <button type="button" onClick={() => void generar()} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700">
                  Crear un día por cada fecha de la edición
                </button>
              )}
            </div>
          ) : (
            <div className="flex flex-wrap gap-2">
              {dias.map(d => (
                <div key={d.id} className="flex items-center">
                  <button
                    type="button"
                    onClick={() => void abrirDia(d).catch(err => mostrarError(err, 'No se pudo abrir el día'))}
                    className={`px-3 py-2 rounded-md text-sm border ${dia?.id === d.id ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-gray-700 border-gray-300 hover:bg-gray-50'}`}
                  >
                    Día {d.numero}{dias.some(x => x.bloque > 1) && ` · F${d.bloque}`} · {diaCalendario(d.fecha)}
                  </button>
                  {esAdmin && (
                    <button type="button" onClick={() => void borrarDia(d)} className="ml-1 text-xs text-red-500 hover:text-red-700" aria-label={`Eliminar día ${d.numero}`}>✕</button>
                  )}
                </div>
              ))}
            </div>
          )}

          {esAdmin && edicionActual && (
            <form onSubmit={agregarFecha} className="flex items-end gap-2 text-sm">
              <label className="block text-gray-700">Agregar un día
                <input type="date" value={nuevaFecha} onChange={e => setNuevaFecha(e.target.value)} className="mt-1 block rounded-md border border-gray-300 px-3 py-2" />
              </label>
              <button type="submit" className="bg-gray-800 text-white px-3 py-2 rounded-md hover:bg-gray-900">Agregar</button>
              <span className="text-xs text-gray-500">En PL agrega los tres días de cada fin de semana; se agrupan solos.</span>
            </form>
          )}
        </section>

        {planilla && (
          <>
            <section className="grid grid-cols-2 md:grid-cols-5 gap-4">
              {[
                ['Esperados', planilla.resumen.esperados, 'text-gray-900'],
                ['Llegaron a oficina', planilla.resumen.en_oficina, 'text-indigo-700'],
                ['En sala', planilla.resumen.en_sala, 'text-green-700'],
                ['Faltan', planilla.resumen.faltaron, 'text-red-700'],
                ['Sin pago', planilla.resumen.sin_pago, 'text-gray-500'],
              ].map(([titulo, valor, color]) => (
                <div key={titulo} className="bg-white rounded-lg shadow p-4">
                  <p className="text-sm text-gray-500">{titulo}</p>
                  <p className={`text-2xl font-semibold ${color}`}>{valor}</p>
                </div>
              ))}
            </section>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <section className="lg:col-span-2 bg-white rounded-lg shadow">
                <div className="p-4 border-b">
                  <input value={texto} onChange={e => setTexto(e.target.value)} placeholder="Buscar por nombre" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                </div>
                {visibles.length === 0 ? (
                  <p className="p-4 text-sm text-gray-500">No hay personas inscritas{texto ? ' con ese nombre' : ''}.</p>
                ) : (
                  <ul className="divide-y">
                    {visibles.map(fila => (
                      <li key={fila.inscripcion} className={`px-4 py-3 flex flex-wrap items-center justify-between gap-3 ${fila.puede_ingresar ? '' : 'bg-gray-50'}`}>
                        <div>
                          <p className="font-medium text-gray-900">{fila.nombre}</p>
                          <p className="text-xs text-gray-500">
                            {fila.celular || 'Sin celular'}
                            {fila.no_continuo && ' · no continuó'}
                            {!fila.puede_ingresar && ` · ${ESTADOS_PAGO[fila.estado_pago]}: no entra`}
                          </p>
                        </div>
                        {fila.puede_ingresar && (
                          <div className="flex gap-2">
                            {(['oficina', 'sala'] as MomentoLlegada[]).map(momento => {
                              const marca = momento === 'oficina' ? fila.llego_oficina : fila.entro_sala
                              const quien = momento === 'oficina' ? fila.oficina_por : fila.sala_por
                              const bloqueado = momento === 'sala' && !fila.llego_oficina
                              return (
                                <button
                                  key={momento}
                                  type="button"
                                  disabled={bloqueado || ocupado === `${fila.inscripcion}-${momento}`}
                                  onClick={() => void marcar(fila, momento)}
                                  title={marca && quien ? `Marcado por ${quien}` : undefined}
                                  className={`min-w-36 px-3 py-2 rounded-md text-sm border disabled:opacity-40 ${marca ? 'bg-green-600 text-white border-green-600' : 'bg-white text-gray-700 border-gray-300 hover:bg-gray-50'}`}
                                >
                                  {momento === 'oficina' ? 'Oficina' : 'Sala'}{marca ? ` ✓ ${hora(marca)}` : ''}
                                </button>
                              )
                            })}
                          </div>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="bg-white rounded-lg shadow p-4">
                <h2 className="text-lg font-semibold text-gray-900 mb-1">Faltan</h2>
                <p className="text-xs text-gray-500 mb-3">Pueden entrar y no han llegado a la oficina este día.</p>
                {planilla.faltaron.length === 0 ? (
                  <p className="text-sm text-green-700">Llegaron todos.</p>
                ) : (
                  <ul className="space-y-2 text-sm">
                    {planilla.faltaron.map(fila => (
                      <li key={fila.inscripcion} className="flex justify-between">
                        <span>{fila.nombre}</span>
                        {fila.celular && <a href={`tel:${fila.celular}`} className="text-indigo-700 hover:underline">{fila.celular}</a>}
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          </>
        )}
      </main>
    </div>
  )
}
