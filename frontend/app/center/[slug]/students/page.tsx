'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, Enrollment, Tenant } from '@/lib/api'
import { useSesionRequerida } from '@/lib/useSesion'

const emptyForm = { name: '', email: '', course: '' }

export default function CenterStudents() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const [center, setCenter] = useState<Tenant | null>(null)
  const [courses, setCourses] = useState<Course[]>([])
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const load = async () => {
    const [tenants, coursesData, enrollmentsData] = await Promise.all([
      api.getTenants(),
      api.getCourses(),
      api.getEnrollments(),
    ])
    const centerData = tenants.find(t => t.slug === slug)
    if (!centerData) throw new Error('Centro no encontrado')
    setCenter(centerData)
    setCourses(coursesData.filter(c => c.tenant === centerData.id))
    setEnrollments(enrollmentsData.filter(e => e.tenant === centerData.id))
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
      await api.createEnrollment({
        tenant: center.id,
        course: form.course,
        new_student_name: form.name,
        new_student_email: form.email,
      })
      setShowForm(false)
      setForm(emptyForm)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo inscribir al estudiante')
    } finally {
      setSaving(false)
    }
  }

  const courseName = (id: number | string) => courses.find(course => String(course.id) === String(id))?.name || 'Curso'

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando estudiantes...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Estudiantes</h1>
              <p className="text-gray-600">{center.name}</p>
            </div>
          </div>
          <button type="button" onClick={() => setShowForm(true)} className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700">+ Inscribir</button>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <p className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
        {showForm && (
          <form onSubmit={handleSubmit} className="mb-8 bg-white rounded-lg shadow p-6 space-y-4">
            <h2 className="text-lg font-semibold">Inscribir estudiante</h2>
            {courses.length === 0 ? (
              <p className="text-gray-600">Primero crea un curso. <button type="button" className="text-blue-600 underline" onClick={() => router.push(`/center/${slug}/courses`)}>Ir a cursos</button></p>
            ) : (
              <>
                <input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Nombre" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                <input required type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="Correo" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                <select required value={form.course} onChange={e => setForm({ ...form, course: e.target.value })} className="w-full rounded-md border border-gray-300 px-3 py-2">
                  <option value="">Selecciona un curso</option>
                  {courses.map(course => <option key={course.id} value={course.id}>{course.name}</option>)}
                </select>
                <div className="flex gap-3">
                  <button type="submit" disabled={saving} className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 disabled:opacity-60">{saving ? 'Guardando...' : 'Inscribir'}</button>
                  <button type="button" onClick={() => setShowForm(false)} className="bg-gray-100 px-4 py-2 rounded-md">Cancelar</button>
                </div>
              </>
            )}
          </form>
        )}
        {enrollments.length === 0 ? (
          <div className="text-center py-12">
            <h3 className="text-lg font-medium text-gray-900 mb-2">No hay estudiantes</h3>
            <button type="button" onClick={() => setShowForm(true)} className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700">Inscribir estudiante</button>
          </div>
        ) : (
          <div className="bg-white rounded-lg shadow divide-y">
            {enrollments.map(enrollment => (
              <div key={enrollment.id} className="flex items-center justify-between px-6 py-4">
                <div>
                  <p className="font-medium text-gray-900">{enrollment.student_name}</p>
                  <p className="text-sm text-gray-500">{enrollment.student_email} · {courseName(enrollment.course)}</p>
                </div>
                <button type="button" onClick={async () => { await api.deleteEnrollment(enrollment.id); await load() }} className="text-sm text-red-600 hover:text-red-800">Quitar</button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
