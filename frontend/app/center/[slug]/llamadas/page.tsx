'use client'

import { FormEvent, useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import {
  api, Course, ESTADOS_LLAMADA, EstadoLlamada, EstudianteGrupo, LlamadaSeguimiento, Tenant,
} from '@/lib/api'
import { auth, ROLES_PANEL_CENTRO, ROLES_SEGUIMIENTO } from '@/lib/auth'
import { diaCalendario, diaEnBogota, hora, horaMinutos, inicioDeSemana, instanteEnBogota, sumarDias } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

const DIAS_SEMANA = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']

const coloresEstado: Record<EstadoLlamada, string> = {
  PROGRAMADA: 'bg-blue-50 border-blue-200',
  REALIZADA: 'bg-green-50 border-green-200',
  NO_REALIZADA: 'bg-red-50 border-red-200',
}

const formVacio = { modo: 'serie', inscripcion: '', hora: '19:00', dias: [0, 3], desde: '', hasta: '', fecha: '' }

export default function CenterLlamadas() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ROLES_SEGUIMIENTO })
  const esAdmin = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO'])))
  const veePanel = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ROLES_PANEL_CENTRO)))
  const esDirector = Boolean(sesion && auth.tieneRol(sesion, slug, ['DIRECTOR']))

  const [center, setCenter] = useState<Tenant | null>(null)
  const [semana, setSemana] = useState(() => inicioDeSemana(diaEnBogota()))
  const [llamadas, setLlamadas] = useState<LlamadaSeguimiento[]>([])
  const [staff, setStaff] = useState('')
  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [edicion, setEdicion] = useState('')
  const [estudiantes, setEstudiantes] = useState<EstudianteGrupo[]>([])
  const [form, setForm] = useState(formVacio)
  const [reprogramando, setReprogramando] = useState<{ id: number | string; fecha: string; hora: string } | null>(null)
  const [mensaje, setMensaje] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  const cargarSemana = async (inicio = semana) =>
    setLlamadas(await api.getLlamadasSeguimiento(slug, { desde: inicio, hasta: sumarDias(inicio, 7) }))

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [tenants, cursos] = await Promise.all([api.getTenants(), api.getCourses(slug)])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
      setEdiciones(cursos)
      const dirigida = cursos.find(c => esDirector && c.director === sesion?.usuario.id)
      setEdicion(String((dirigida ?? cursos[0])?.id ?? ''))
    }
    cargar()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion, esDirector])

  useEffect(() => {
    if (!slug || !sesion) return
    cargarSemana(semana).catch(err => setError(err instanceof Error ? err.message : 'No se pudo cargar la semana'))
  }, [slug, sesion, semana])

  useEffect(() => {
    if (!edicion || !sesion) return
    api.getGrupos(slug, edicion)
      .then(datos => {
        const dirige = esDirector && ediciones.some(e => String(e.id) === edicion && e.director === sesion.usuario.id)
        const todos = esAdmin || dirige
          ? [...datos.grupos.flatMap(g => g.estudiantes), ...datos.sin_asignar]
          : datos.grupos.find(g => g.staff === sesion.usuario.id)?.estudiantes ?? []
        setEstudiantes(todos.sort((a, b) => a.nombre.localeCompare(b.nombre)))
        setForm(actual => ({ ...actual, inscripcion: String(todos[0]?.inscripcion ?? '') }))
      })
      .catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar los estudiantes'))
  }, [slug, edicion, sesion, esAdmin, esDirector, ediciones])

  const ejecutar = async (accion: () => Promise<unknown>, exito?: string) => {
    setSaving(true)
    setError(null)
    setMensaje(null)
    try {
      await accion()
      await cargarSemana()
      if (exito) setMensaje(exito)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar')
    } finally {
      setSaving(false)
    }
  }

  const agendar = (event: FormEvent) => {
    event.preventDefault()
    if (form.modo === 'una') {
      void ejecutar(
        () => api.createLlamadaSeguimiento(slug, { inscripcion: form.inscripcion, fecha_hora: instanteEnBogota(form.fecha, form.hora) }),
        'Llamada agendada.',
      )
      return
    }
    void ejecutar(async () => {
      const resultado = await api.programarSeguimiento(slug, {
        inscripcion: form.inscripcion,
        hora: form.hora,
        dias_semana: form.dias,
        ...(form.desde ? { desde: form.desde } : {}),
        ...(form.hasta ? { hasta: form.hasta } : {}),
      })
      setMensaje(`${resultado.llamadas.length} llamadas agendadas hasta el ${diaCalendario(resultado.hasta)}.`)
    })
  }

  const cambiarDia = (dia: number) =>
    setForm({ ...form, dias: form.dias.includes(dia) ? form.dias.filter(d => d !== dia) : [...form.dias, dia].sort() })

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando calendario...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  const staffDeLaSemana = Array.from(new Map(llamadas.filter(l => l.staff).map(l => [String(l.staff), l.staff_nombre ?? ''])).entries())
  const visibles = llamadas.filter(l => !staff || String(l.staff) === staff)
  const hoy = diaEnBogota()
  const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(veePanel ? `/center/${slug}/dashboard` : `/center/${slug}/mi-grupo`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Llamadas de seguimiento</h1>
              <p className="text-gray-600">{center.name} · el estudiante llama; el staff espera a la hora acordada</p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
        {mensaje && <p className="rounded-md bg-green-50 px-4 py-3 text-sm text-green-700">{mensaje}</p>}

        <form onSubmit={agendar} className="bg-white rounded-lg shadow p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <h2 className="text-lg font-semibold text-gray-900">Agendar</h2>
            <div className="flex gap-2 text-sm">
              {[['serie', 'Dos por semana'], ['una', 'Una llamada']].map(([modo, etiqueta]) => (
                <button key={modo} type="button" onClick={() => setForm({ ...form, modo })}
                  className={`px-3 py-1 rounded-full ${form.modo === modo ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-700'}`}>
                  {etiqueta}
                </button>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
            <label className="block text-xs font-medium text-gray-700">Edición
              <select value={edicion} onChange={e => setEdicion(e.target.value)} className={campo}>
                {ediciones.map(e => <option key={e.id} value={String(e.id)}>{e.name}</option>)}
              </select>
            </label>
            <label className="block text-xs font-medium text-gray-700">Estudiante
              <select required value={form.inscripcion} onChange={e => setForm({ ...form, inscripcion: e.target.value })} className={campo}>
                {estudiantes.length === 0 && <option value="">Sin estudiantes en tu grupo</option>}
                {estudiantes.map(e => <option key={e.inscripcion} value={String(e.inscripcion)}>{e.nombre}</option>)}
              </select>
            </label>
            {form.modo === 'una' && (
              <label className="block text-xs font-medium text-gray-700">Fecha
                <input required type="date" min={hoy} value={form.fecha} onChange={e => setForm({ ...form, fecha: e.target.value })} className={campo} />
              </label>
            )}
            <label className="block text-xs font-medium text-gray-700">Hora
              <input required type="time" value={form.hora} onChange={e => setForm({ ...form, hora: e.target.value })} className={campo} />
            </label>
          </div>
          {form.modo === 'serie' && (
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
              <fieldset className="md:col-span-2">
                <legend className="text-xs font-medium text-gray-700">Días de la semana</legend>
                <div className="mt-1 flex flex-wrap gap-2">
                  {DIAS_SEMANA.map((nombre, dia) => (
                    <label key={nombre} className={`px-3 py-1 rounded-md border text-sm cursor-pointer ${form.dias.includes(dia) ? 'bg-indigo-50 border-indigo-400 text-indigo-800' : 'border-gray-300 text-gray-600'}`}>
                      <input type="checkbox" className="sr-only" checked={form.dias.includes(dia)} onChange={() => cambiarDia(dia)} />
                      {nombre}
                    </label>
                  ))}
                </div>
              </fieldset>
              <label className="block text-xs font-medium text-gray-700">Desde (por defecto, mañana)
                <input type="date" min={hoy} value={form.desde} onChange={e => setForm({ ...form, desde: e.target.value })} className={campo} />
              </label>
              <label className="block text-xs font-medium text-gray-700">Hasta (por defecto, el siguiente encuentro)
                <input type="date" min={hoy} value={form.hasta} onChange={e => setForm({ ...form, hasta: e.target.value })} className={campo} />
              </label>
            </div>
          )}
          <button type="submit" disabled={saving || !form.inscripcion || (form.modo === 'serie' && form.dias.length === 0)} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60 text-sm">
            {saving ? 'Agendando...' : 'Agendar'}
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-3 text-sm">
          <button type="button" onClick={() => setSemana(sumarDias(semana, -7))} className="px-3 py-1 rounded-md bg-white shadow hover:bg-gray-50">← Semana anterior</button>
          <button type="button" onClick={() => setSemana(inicioDeSemana(hoy))} className="px-3 py-1 rounded-md bg-white shadow hover:bg-gray-50">Esta semana</button>
          <button type="button" onClick={() => setSemana(sumarDias(semana, 7))} className="px-3 py-1 rounded-md bg-white shadow hover:bg-gray-50">Semana siguiente →</button>
          <span className="text-gray-600">{diaCalendario(semana)} – {diaCalendario(sumarDias(semana, 6))}</span>
          {(esAdmin || esDirector) && staffDeLaSemana.length > 0 && (
            <select value={staff} onChange={e => setStaff(e.target.value)} className="rounded-md border border-gray-300 px-3 py-1">
              <option value="">Todo el staff</option>
              {staffDeLaSemana.map(([id, nombre]) => <option key={id} value={id}>{nombre}</option>)}
            </select>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-7 gap-3">
          {DIAS_SEMANA.map((nombre, indice) => {
            const dia = sumarDias(semana, indice)
            const delDia = visibles.filter(l => diaEnBogota(l.fecha_hora) === dia)
            return (
              <section key={dia} className={`rounded-lg bg-white shadow p-3 space-y-2 ${dia === hoy ? 'ring-2 ring-indigo-400' : ''}`}>
                <h3 className="text-sm font-semibold text-gray-900">{nombre} {dia.slice(8)}</h3>
                {delDia.length === 0 && <p className="text-xs text-gray-400">Sin llamadas</p>}
                {delDia.map(llamada => (
                  <article key={llamada.id} className={`rounded-md border p-2 text-xs space-y-1 ${coloresEstado[llamada.estado]}`}>
                    <p className="font-semibold text-gray-900">{hora(llamada.fecha_hora)} · {llamada.estudiante_nombre}</p>
                    <p className="text-gray-600">{llamada.course_name}{(esAdmin || esDirector) && llamada.staff_nombre && ` · ${llamada.staff_nombre}`}</p>
                    {llamada.celular && <a href={`tel:${llamada.celular}`} className="text-indigo-700 hover:underline">{llamada.celular}</a>}
                    <p className="font-medium">{ESTADOS_LLAMADA[llamada.estado]}{llamada.reprogramada_en && ' · reprogramada'}</p>
                    {llamada.estado === 'PROGRAMADA' && (
                      <div className="flex flex-wrap gap-2">
                        <button type="button" disabled={saving} onClick={() => void ejecutar(() => api.updateLlamadaSeguimiento(slug, llamada.id, { estado: 'REALIZADA' }))} className="text-green-700 hover:underline">Realizada</button>
                        <button type="button" disabled={saving} onClick={() => void ejecutar(() => api.updateLlamadaSeguimiento(slug, llamada.id, { estado: 'NO_REALIZADA' }))} className="text-red-700 hover:underline">No se hizo</button>
                        <button type="button" disabled={saving} onClick={() => window.confirm('¿Eliminar esta llamada?') && void ejecutar(() => api.deleteLlamadaSeguimiento(slug, llamada.id))} className="text-gray-500 hover:underline">Eliminar</button>
                      </div>
                    )}
                    {llamada.estado === 'NO_REALIZADA' && !llamada.reprogramada_en && (
                      reprogramando?.id === llamada.id ? (
                        <div className="space-y-1">
                          <input type="date" min={hoy} value={reprogramando.fecha} onChange={e => setReprogramando({ ...reprogramando, fecha: e.target.value })} className="w-full rounded border border-gray-300 px-1 py-0.5" />
                          <input type="time" value={reprogramando.hora} onChange={e => setReprogramando({ ...reprogramando, hora: e.target.value })} className="w-full rounded border border-gray-300 px-1 py-0.5" />
                          <div className="flex gap-2">
                            <button type="button" disabled={saving || !reprogramando.fecha} onClick={() => void ejecutar(async () => {
                              await api.reprogramarLlamada(slug, llamada.id, instanteEnBogota(reprogramando.fecha, reprogramando.hora))
                              setReprogramando(null)
                            }, 'Llamada reprogramada.')} className="text-indigo-700 hover:underline">Guardar</button>
                            <button type="button" onClick={() => setReprogramando(null)} className="text-gray-500 hover:underline">Cancelar</button>
                          </div>
                        </div>
                      ) : (
                        <button type="button" onClick={() => setReprogramando({ id: llamada.id, fecha: '', hora: horaMinutos(llamada.fecha_hora) })} className="text-indigo-700 hover:underline">Reprogramar</button>
                      )
                    )}
                  </article>
                ))}
              </section>
            )
          })}
        </div>
      </main>
    </div>
  )
}
