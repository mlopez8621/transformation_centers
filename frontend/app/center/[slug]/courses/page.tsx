'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, Entrenador, Miembro, NIVELES, PeriodoEntrenador, Program, Tenant } from '@/lib/api'
import { auth } from '@/lib/auth'
import { fechaHora, pesos } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

const emptyForm = { name: '', program: '', start_date: '', end_date: '', max_students: 20, valor: 0 }

export default function CenterCourses() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const puedeGestionar = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )
  const [center, setCenter] = useState<Tenant | null>(null)
  const [programs, setPrograms] = useState<Program[]>([])
  const [courses, setCourses] = useState<Course[]>([])
  const [entrenadores, setEntrenadores] = useState<Entrenador[]>([])
  const [directores, setDirectores] = useState<Miembro[]>([])
  const [historiales, setHistoriales] = useState<Record<string, PeriodoEntrenador[]>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const load = async () => {
    const [tenants, programsData, coursesData, entrenadoresData] = await Promise.all([
      api.getTenants(),
      api.getPrograms(slug),
      api.getCourses(slug),
      api.getEntrenadores(slug, true),
    ])
    const centerData = tenants.find(t => t.slug === slug)
    if (!centerData) throw new Error('Centro no encontrado')
    setCenter(centerData)
    setPrograms(programsData)
    setCourses(coursesData)
    setEntrenadores(entrenadoresData)
    if (puedeGestionar) {
      const miembros = await api.getMiembros(slug)
      setDirectores(miembros.filter(m => m.roles.includes('DIRECTOR')))
    }
    return centerData
  }

  const cargarHistorial = async (curso: Course) => {
    setHistoriales(actual => ({ ...actual, [curso.id]: [] }))
    const historial = await api.getHistorialEntrenadores(slug, curso.id)
    setHistoriales(actual => ({ ...actual, [curso.id]: historial }))
  }

  const alternarHistorial = (curso: Course) => {
    if (historiales[curso.id]) {
      setHistoriales(({ [curso.id]: _, ...resto }) => resto)
      return
    }
    cargarHistorial(curso).catch(err => setError(err instanceof Error ? err.message : 'No se pudo cargar el historial'))
  }

  const cambiarValor = async (curso: Course) => {
    const texto = window.prompt(
      `Nuevo valor de ${curso.name} (pesos). No cambia el valor de quienes ya están inscritos:`,
      String(curso.valor),
    )
    if (texto === null) return
    setError(null)
    try {
      await api.updateCourse(slug, curso.id, { valor: Number(texto.replaceAll(/\D/g, '')) })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cambiar el valor')
    }
  }

  const cambiarEntrenador = async (curso: Course, entrenador: string) => {
    setError(null)
    try {
      if (entrenador) await api.asignarEntrenador(slug, curso.id, entrenador)
      else await api.quitarEntrenador(slug, curso.id)
      await load()
      if (historiales[curso.id]) await cargarHistorial(curso)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cambiar el entrenador')
    }
  }

  const cambiarDirector = async (curso: Course, director: string) => {
    setError(null)
    try {
      await api.updateCourse(slug, curso.id, { director: director ? Number(director) : null })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cambiar el director')
    }
  }

  useEffect(() => {
    if (!slug || !sesion) return
    load()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion, puedeGestionar])

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!center) return
    setSaving(true)
    setError(null)
    try {
      await api.createCourse(slug, {
        name: form.name,
        program: form.program,
        start_date: form.start_date,
        end_date: form.end_date,
        max_students: Number(form.max_students),
        valor: Number(form.valor),
        status: 'scheduled',
      })
      setShowForm(false)
      setForm(emptyForm)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear el curso')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (course: Course) => {
    if (!window.confirm(`¿Eliminar el curso "${course.name}"?`)) return
    try {
      await api.deleteCourse(slug, course.id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar el curso')
    }
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando cursos...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Cursos</h1>
              <p className="text-gray-600">{center.name}</p>
            </div>
          </div>
          <button type="button" onClick={() => setShowForm(true)} className="bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700">+ Nuevo Curso</button>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <p className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
        {showForm && (
          <form onSubmit={handleSubmit} className="mb-8 bg-white rounded-lg shadow p-6 space-y-4">
            <h2 className="text-lg font-semibold">Nuevo curso</h2>
            {programs.length === 0 ? (
              <p className="text-gray-600">Primero crea un programa. <button type="button" className="text-blue-600 underline" onClick={() => router.push(`/center/${slug}/programs`)}>Ir a programas</button></p>
            ) : (
              <>
                <label className="block text-sm font-medium text-gray-700">Nombre del curso
                  <input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Ej: Básico 5" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                </label>
                <label className="block text-sm font-medium text-gray-700">Programa al que pertenece
                  <select required value={form.program} onChange={e => setForm({ ...form, program: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2">
                    <option value="">Selecciona un programa</option>
                    {programs.map(program => <option key={program.id} value={program.id}>{program.name}</option>)}
                  </select>
                </label>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <label className="block text-sm font-medium text-gray-700">Fecha y hora de inicio
                    <input required type="datetime-local" value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Fecha y hora de fin
                    <input required type="datetime-local" value={form.end_date} onChange={e => setForm({ ...form, end_date: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Cupo máximo
                    <input required type="number" min={1} value={form.max_students} onChange={e => setForm({ ...form, max_students: Number(e.target.value) })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Valor (pesos)
                    <input required type="number" min={0} value={form.valor} onChange={e => setForm({ ...form, valor: Number(e.target.value) })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                </div>
                <div className="flex gap-3">
                  <button type="submit" disabled={saving} className="bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 disabled:opacity-60">{saving ? 'Guardando...' : 'Guardar'}</button>
                  <button type="button" onClick={() => setShowForm(false)} className="bg-gray-100 px-4 py-2 rounded-md">Cancelar</button>
                </div>
              </>
            )}
          </form>
        )}
        {courses.length === 0 ? (
          <div className="text-center py-12">
            <h3 className="text-lg font-medium text-gray-900 mb-2">No hay cursos</h3>
            <button type="button" onClick={() => setShowForm(true)} className="bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700">Crear primer curso</button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {courses.map(course => (
              <div key={course.id} className="bg-white rounded-lg shadow p-6">
                <h3 className="text-xl font-semibold text-gray-900">{course.name}</h3>
                {course.nivel && <p className="text-sm text-gray-500">{NIVELES[course.nivel]}</p>}
                <p className="text-gray-600 mt-2">{fechaHora(course.start_date)} — {fechaHora(course.end_date)}</p>
                <p className="text-sm text-gray-500 mt-1">{course.current_students}/{course.max_students} estudiantes</p>
                <p className="text-sm text-gray-700 mt-1">
                  Valor: {pesos(course.valor)}
                  {puedeGestionar && <button type="button" onClick={() => void cambiarValor(course)} className="ml-2 text-xs text-blue-600 hover:underline">cambiar</button>}
                </p>
                <div className="mt-4 border-t pt-4">
                  <p className="text-sm font-medium text-gray-700">Director <span className="font-normal text-gray-500">(del equipo del centro: gestiona los grupos de la edición)</span></p>
                  {puedeGestionar ? (
                    <select
                      value={course.director ? String(course.director) : ''}
                      onChange={e => void cambiarDirector(course, e.target.value)}
                      className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                    >
                      <option value="">Sin director</option>
                      {course.director && !directores.some(d => d.id === course.director) && (
                        <option value={String(course.director)}>{course.director_nombre} (sin rol activo)</option>
                      )}
                      {directores.map(d => <option key={d.id} value={String(d.id)}>{[d.first_name, d.last_name].filter(Boolean).join(' ') || d.email}</option>)}
                    </select>
                  ) : (
                    <p className="text-gray-600 text-sm">{course.director_nombre || 'Sin director'}</p>
                  )}
                  {puedeGestionar && directores.length === 0 && (
                    <p className="text-xs text-gray-500 mt-1">
                      No hay directores. <button type="button" className="text-blue-600 underline" onClick={() => router.push(`/center/${slug}/equipo`)}>Créalo en Equipo del centro</button>
                    </p>
                  )}
                </div>
                <div className="mt-4 border-t pt-4">
                  <p className="text-sm font-medium text-gray-700">Entrenador</p>
                  {puedeGestionar ? (
                    <select
                      value={course.entrenador ? String(course.entrenador.entrenador) : ''}
                      onChange={e => void cambiarEntrenador(course, e.target.value)}
                      className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                    >
                      <option value="">Sin entrenador</option>
                      {course.entrenador && !entrenadores.some(e => String(e.id) === String(course.entrenador?.entrenador)) && (
                        <option value={String(course.entrenador.entrenador)}>{course.entrenador.entrenador_nombre} (inactivo)</option>
                      )}
                      {entrenadores.map(e => <option key={e.id} value={String(e.id)}>{e.nombre} · {e.telefono}</option>)}
                    </select>
                  ) : (
                    <p className="text-gray-600 text-sm">
                      {course.entrenador ? `${course.entrenador.entrenador_nombre} · ${course.entrenador.entrenador_telefono}` : 'Sin entrenador'}
                    </p>
                  )}
                  {course.entrenador && <p className="text-xs text-gray-400 mt-1">Desde {fechaHora(course.entrenador.desde)}</p>}
                  {puedeGestionar && entrenadores.length === 0 && (
                    <p className="text-xs text-gray-500 mt-1">
                      No hay entrenadores activos. <button type="button" className="text-blue-600 underline" onClick={() => router.push(`/center/${slug}/entrenadores`)}>Ir al directorio</button>
                    </p>
                  )}
                  <button type="button" onClick={() => alternarHistorial(course)} className="mt-2 text-xs text-blue-600 hover:underline">
                    {historiales[course.id] ? 'Ocultar historial' : 'Ver historial'}
                  </button>
                  {historiales[course.id] && (
                    historiales[course.id].length === 0 ? (
                      <p className="text-xs text-gray-500 mt-1">Sin entrenadores registrados.</p>
                    ) : (
                      <ul className="mt-2 space-y-1 text-xs text-gray-600">
                        {historiales[course.id].map(periodo => (
                          <li key={periodo.id}>
                            <span className="font-medium">{periodo.entrenador_nombre}</span>: {fechaHora(periodo.desde)} — {periodo.hasta ? fechaHora(periodo.hasta) : 'actual'}
                          </li>
                        ))}
                      </ul>
                    )
                  )}
                </div>
                <button type="button" onClick={() => handleDelete(course)} className="mt-4 bg-red-600 text-white px-3 py-1 rounded-md text-sm">Eliminar</button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
