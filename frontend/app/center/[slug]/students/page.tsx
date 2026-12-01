'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, Enrollment, ESTADOS_PAGO, EstadoPago, Tenant } from '@/lib/api'
import { auth } from '@/lib/auth'
import { pesos } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'
import PagosInscripcion from './PagosInscripcion'

const emptyForm = { name: '', email: '', celular: '', course: '', valor: 0, angel_nombre: '', angel_celular: '' }

const coloresEstado: Record<EstadoPago, string> = {
  PENDIENTE: 'bg-red-100 text-red-800',
  ACUERDO: 'bg-yellow-100 text-yellow-800',
  COMPLETO: 'bg-green-100 text-green-800',
}

export default function CenterStudents() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const esAdmin = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )
  const [filtroEstado, setFiltroEstado] = useState<EstadoPago | ''>('')
  const [abierta, setAbierta] = useState<number | string | null>(null)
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
      api.getCourses(slug),
      api.getEnrollments(slug),
    ])
    const centerData = tenants.find(t => t.slug === slug)
    if (!centerData) throw new Error('Centro no encontrado')
    setCenter(centerData)
    setCourses(coursesData)
    setEnrollments(enrollmentsData)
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
      await api.createEnrollment(slug, {
        course: form.course,
        new_student_name: form.name,
        new_student_email: form.email,
        new_student_celular: form.celular,
        angel_nombre: form.angel_nombre,
        angel_celular: form.angel_celular,
        valor: Number(form.valor),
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

  const elegirCurso = (id: string) => {
    const curso = courses.find(course => String(course.id) === id)
    setForm({ ...form, course: id, valor: curso?.valor ?? 0 })
  }

  const cambiarValor = async (enrollment: Enrollment) => {
    const texto = window.prompt(`Nuevo valor para ${enrollment.student_name} (pesos):`, String(enrollment.valor))
    if (texto === null) return
    const valor = Number(texto.replaceAll(/\D/g, ''))
    setError(null)
    try {
      await api.updateEnrollment(slug, enrollment.id, { valor })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cambiar el valor')
    }
  }

  const marcarContinuidad = async (enrollment: Enrollment) => {
    const abandono = enrollment.status !== 'dropped'
    const pregunta = abandono
      ? `¿Marcar que ${enrollment.student_name} no continuó? Pasará a prospectos.`
      : `¿Marcar que ${enrollment.student_name} sí continúa?`
    if (!window.confirm(pregunta)) return
    setError(null)
    try {
      await api.updateEnrollment(slug, enrollment.id, { status: abandono ? 'dropped' : 'approved' })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo actualizar la inscripción')
    }
  }

  const quitar = async (enrollment: Enrollment) => {
    if (!window.confirm(`¿Quitar la inscripción de ${enrollment.student_name}?`)) return
    setError(null)
    try {
      await api.deleteEnrollment(slug, enrollment.id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo quitar la inscripción')
    }
  }

  const visibles = filtroEstado ? enrollments.filter(e => e.estado_pago === filtroEstado) : enrollments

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
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Nombre" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                  <input required type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="Correo" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                  <input required type="tel" value={form.celular} onChange={e => setForm({ ...form, celular: e.target.value })} placeholder="Celular" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <select required value={form.course} onChange={e => elegirCurso(e.target.value)} className="md:col-span-2 w-full rounded-md border border-gray-300 px-3 py-2">
                    <option value="">Selecciona un curso</option>
                    {courses.map(course => <option key={course.id} value={course.id}>{course.name} · {pesos(course.valor)}</option>)}
                  </select>
                  <label className="block text-sm text-gray-700">Valor a pagar (pesos)
                    <input required type="number" min={0} value={form.valor} onChange={e => setForm({ ...form, valor: Number(e.target.value) })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
                  </label>
                </div>
                <fieldset className="rounded-md border border-gray-200 p-4">
                  <legend className="px-1 text-sm font-medium text-gray-700">Ángel (quien lo invitó)</legend>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <input required value={form.angel_nombre} onChange={e => setForm({ ...form, angel_nombre: e.target.value })} placeholder="Nombre del ángel" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                    <input required type="tel" value={form.angel_celular} onChange={e => setForm({ ...form, angel_celular: e.target.value })} placeholder="Celular del ángel" className="w-full rounded-md border border-gray-300 px-3 py-2" />
                  </div>
                  <p className="mt-2 text-xs text-gray-500">Si la persona ya tiene ficha en el centro, se actualizan su celular y su ángel.</p>
                </fieldset>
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
          <>
          <div className="mb-4 flex items-center gap-3">
            <label htmlFor="filtro-estado" className="text-sm text-gray-700">Estado de pago</label>
            <select id="filtro-estado" value={filtroEstado} onChange={e => setFiltroEstado(e.target.value as EstadoPago | '')} className="rounded-md border border-gray-300 px-3 py-1 text-sm">
              <option value="">Todos</option>
              {Object.entries(ESTADOS_PAGO).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
            <span className="text-sm text-gray-500">{visibles.length} de {enrollments.length}</span>
          </div>
          <div className="bg-white rounded-lg shadow divide-y">
            {visibles.map(enrollment => (
              <div key={enrollment.id} className="px-6 py-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  {enrollment.persona ? (
                    <button type="button" onClick={() => router.push(`/center/${slug}/personas?id=${enrollment.persona?.id}`)} className="font-medium text-gray-900 hover:text-purple-700 hover:underline">
                      {enrollment.student_name}
                    </button>
                  ) : (
                    <p className="font-medium text-gray-900">{enrollment.student_name}</p>
                  )}
                  <p className="text-sm text-gray-500">
                    {enrollment.student_email}{enrollment.persona?.celular && ` · ${enrollment.persona.celular}`} · {courseName(enrollment.course)}
                  </p>
                  <p className="text-xs text-gray-400">
                    Ángel: {enrollment.persona?.angel_nombre ? `${enrollment.persona.angel_nombre} · ${enrollment.persona.angel_celular}` : 'sin registrar'}
                  </p>
                </div>
                <div className="text-right space-y-1">
                  {enrollment.status === 'dropped' && (
                    <span className="mr-2 inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-gray-200 text-gray-700">No continuó</span>
                  )}
                  <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${coloresEstado[enrollment.estado_pago]}`}>
                    {ESTADOS_PAGO[enrollment.estado_pago]}
                  </span>
                  <p className="text-sm text-gray-700">
                    {pesos(enrollment.pagado)} de {pesos(enrollment.valor)}
                    {esAdmin && <button type="button" onClick={() => void cambiarValor(enrollment)} className="ml-2 text-xs text-blue-600 hover:underline">cambiar valor</button>}
                  </p>
                  {enrollment.saldo > 0 && <p className="text-xs text-gray-500">Falta {pesos(enrollment.saldo)}</p>}
                  <div className="space-x-3">
                    <button type="button" onClick={() => setAbierta(abierta === enrollment.id ? null : enrollment.id)} className="text-sm text-purple-600 hover:underline">
                      {abierta === enrollment.id ? 'Ocultar pagos' : 'Pagos'}
                    </button>
                    <button type="button" onClick={() => void marcarContinuidad(enrollment)} className="text-sm text-amber-700 hover:underline">
                      {enrollment.status === 'dropped' ? 'Sí continúa' : 'No continuó'}
                    </button>
                    <button type="button" onClick={() => void quitar(enrollment)} className="text-sm text-red-600 hover:text-red-800">Quitar</button>
                  </div>
                </div>
              </div>
              {abierta === enrollment.id && (
                <PagosInscripcion centro={slug} inscripcion={enrollment} puedeEliminar={esAdmin} onCambio={load} />
              )}
              </div>
            ))}
          </div>
          </>
        )}
      </main>
    </div>
  )
}
