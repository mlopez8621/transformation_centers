'use client'

import { useState, useEffect, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Nivel, NIVELES, Program, Tenant } from '@/lib/api'
import { useSesionRequerida } from '@/lib/useSesion'

const emptyForm = {
  name: '',
  nivel: 'BASICO' as Nivel,
  description: '',
  program_type: 'course',
  duration_hours: 40,
  difficulty_level: 1,
  prerequisites: '',
}

const typeLabels: Record<string, string> = {
  technical: 'Técnico',
  vocational: 'Vocacional',
  certification: 'Certificación',
  workshop: 'Taller',
  course: 'Curso',
}

export default function CenterPrograms() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })

  const [center, setCenter] = useState<Tenant | null>(null)
  const [programs, setPrograms] = useState<Program[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<number | string | null>(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const load = async () => {
    const [tenants, programsData] = await Promise.all([
      api.getTenants(),
      api.getPrograms(slug),
    ])
    const centerData = tenants.find(t => t.slug === slug)
    if (!centerData) throw new Error('Centro no encontrado')
    setCenter(centerData)
    setPrograms(programsData)
    return centerData
  }

  useEffect(() => {
    if (!slug || !sesion) return
    load()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  const openCreate = () => {
    setEditingId(null)
    setForm(emptyForm)
    setShowForm(true)
    setError(null)
  }

  const openEdit = (program: Program) => {
    setEditingId(program.id)
    setForm({
      name: program.name,
      nivel: program.nivel,
      description: program.description,
      program_type: program.program_type,
      duration_hours: program.duration_hours,
      difficulty_level: program.difficulty_level,
      prerequisites: program.prerequisites || '',
    })
    setShowForm(true)
    setError(null)
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!center) return
    setSaving(true)
    setError(null)
    try {
      const payload = { ...form, is_active: true }
      if (editingId) await api.updateProgram(slug, editingId, payload)
      else await api.createProgram(slug, payload)
      setShowForm(false)
      setEditingId(null)
      setForm(emptyForm)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar el programa')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (program: Program) => {
    if (!window.confirm(`¿Eliminar el programa "${program.name}"?`)) return
    setError(null)
    try {
      await api.deleteProgram(slug, program.id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar el programa')
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-600">Cargando programas...</p>
      </div>
    )
  }

  if (!center) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-600">{error || 'Centro no encontrado'}</p>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex justify-between items-center">
            <div className="flex items-center space-x-4">
              <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">
                ← Volver
              </button>
              <div>
                <h1 className="text-3xl font-bold text-gray-900">Programas</h1>
                <p className="text-gray-600">{center.name}</p>
              </div>
            </div>
            <button type="button" onClick={openCreate} className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors">
              + Nuevo Programa
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <p className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        {showForm && (
          <form onSubmit={handleSubmit} className="mb-8 bg-white rounded-lg shadow p-6 space-y-4">
            <h2 className="text-lg font-semibold text-gray-900">{editingId ? 'Editar programa' : 'Nuevo programa'}</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <label className="block text-sm font-medium text-gray-700">Nombre
                <input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Ej: Básico" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
              </label>
              <label className="block text-sm font-medium text-gray-700">Nivel
                <select required value={form.nivel} onChange={e => setForm({ ...form, nivel: e.target.value as Nivel })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2">
                  {Object.entries(NIVELES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                </select>
              </label>
            </div>
            <label className="block text-sm font-medium text-gray-700">Descripción
              <textarea required value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} placeholder="De qué trata el programa" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
            </label>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <label className="block text-sm font-medium text-gray-700">Tipo
                <select value={form.program_type} onChange={e => setForm({ ...form, program_type: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2">
                  {Object.entries(typeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                </select>
              </label>
              <label className="block text-sm font-medium text-gray-700">Duración (horas)
                <input required type="number" min={1} value={form.duration_hours} onChange={e => setForm({ ...form, duration_hours: Number(e.target.value) })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
              </label>
              <label className="block text-sm font-medium text-gray-700">Dificultad (1 fácil – 5 difícil)
                <input required type="number" min={1} max={5} value={form.difficulty_level} onChange={e => setForm({ ...form, difficulty_level: Number(e.target.value) })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
              </label>
            </div>
            <label className="block text-sm font-medium text-gray-700">Prerrequisitos
              <input value={form.prerequisites} onChange={e => setForm({ ...form, prerequisites: e.target.value })} placeholder="Ej: Ninguno" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
            </label>
            <div className="flex gap-3">
              <button type="submit" disabled={saving} className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 disabled:opacity-60">
                {saving ? 'Guardando...' : 'Guardar'}
              </button>
              <button type="button" onClick={() => setShowForm(false)} className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200">
                Cancelar
              </button>
            </div>
          </form>
        )}

        {programs.length === 0 ? (
          <div className="text-center py-12">
            <h3 className="text-lg font-medium text-gray-900 mb-2">No hay programas</h3>
            <p className="text-gray-600 mb-6">Comienza creando tu primer programa de transformación</p>
            <button type="button" onClick={openCreate} className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors">
              Crear Primer Programa
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {programs.map(program => (
              <div key={program.id} className="bg-white rounded-lg shadow-md p-6">
                <div className="flex justify-between items-start mb-4">
                  <h3 className="text-xl font-semibold text-gray-900">{program.name}</h3>
                  <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm">{program.duration_hours} horas</span>
                </div>
                <p className="text-gray-600 mb-2">{program.description}</p>
                <p className="text-sm text-gray-500 mb-4">
                  {NIVELES[program.nivel] ?? program.nivel} · {typeLabels[program.program_type] || program.program_type}
                </p>
                <div className="flex space-x-2">
                  <button type="button" onClick={() => openEdit(program)} className="bg-blue-600 text-white px-3 py-1 rounded-md hover:bg-blue-700 text-sm">Editar</button>
                  <button type="button" onClick={() => handleDelete(program)} className="bg-red-600 text-white px-3 py-1 rounded-md hover:bg-red-700 text-sm">Eliminar</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
