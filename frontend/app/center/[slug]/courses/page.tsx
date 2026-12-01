'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, NIVELES, Program, Tenant } from '@/lib/api'
import { fechaHora } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

const emptyForm = { name: '', program: '', start_date: '', end_date: '', max_students: 20 }

export default function CenterCourses() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const [center, setCenter] = useState<Tenant | null>(null)
  const [programs, setPrograms] = useState<Program[]>([])
  const [courses, setCourses] = useState<Course[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const load = async () => {
    const [tenants, programsData, coursesData] = await Promise.all([
      api.getTenants(),
      api.getPrograms(slug),
      api.getCourses(slug),
    ])
    const centerData = tenants.find(t => t.slug === slug)
    if (!centerData) throw new Error('Centro no encontrado')
    setCenter(centerData)
    setPrograms(programsData)
    setCourses(coursesData)
    return centerData
  }

  useEffect(() => {
    if (!slug || !sesion) return
    load()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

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
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <label className="block text-sm font-medium text-gray-700">Fecha y hora de inicio
                    <input required type="datetime-local" value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Fecha y hora de fin
                    <input required type="datetime-local" value={form.end_date} onChange={e => setForm({ ...form, end_date: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Cupo máximo
                    <input required type="number" min={1} value={form.max_students} onChange={e => setForm({ ...form, max_students: Number(e.target.value) })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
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
                <button type="button" onClick={() => handleDelete(course)} className="mt-4 bg-red-600 text-white px-3 py-1 rounded-md text-sm">Eliminar</button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
