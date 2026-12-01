'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Entrenador, Tenant } from '@/lib/api'
import { auth } from '@/lib/auth'
import { useSesionRequerida } from '@/lib/useSesion'

const emptyForm = { nombre: '', telefono: '', email: '', notas: '' }

export default function CenterEntrenadores() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const puedeGestionar = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )

  const [center, setCenter] = useState<Tenant | null>(null)
  const [entrenadores, setEntrenadores] = useState<Entrenador[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<number | string | null>(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const load = async () => {
    const [tenants, entrenadoresData] = await Promise.all([
      api.getTenants(),
      api.getEntrenadores(slug),
    ])
    const centerData = tenants.find(t => t.slug === slug)
    if (!centerData) throw new Error('Centro no encontrado')
    setCenter(centerData)
    setEntrenadores(entrenadoresData)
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

  const openEdit = (entrenador: Entrenador) => {
    setEditingId(entrenador.id)
    setForm({
      nombre: entrenador.nombre,
      telefono: entrenador.telefono,
      email: entrenador.email,
      notas: entrenador.notas,
    })
    setShowForm(true)
    setError(null)
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      if (editingId) await api.updateEntrenador(slug, editingId, form)
      else await api.createEntrenador(slug, form)
      setShowForm(false)
      setEditingId(null)
      setForm(emptyForm)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar el entrenador')
    } finally {
      setSaving(false)
    }
  }

  const cambiarActivo = async (entrenador: Entrenador) => {
    setError(null)
    try {
      await api.updateEntrenador(slug, entrenador.id, { activo: !entrenador.activo })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo actualizar el entrenador')
    }
  }

  const handleDelete = async (entrenador: Entrenador) => {
    if (!window.confirm(`¿Eliminar a "${entrenador.nombre}" del directorio?`)) return
    setError(null)
    try {
      await api.deleteEntrenador(slug, entrenador.id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar el entrenador')
    }
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando entrenadores...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Entrenadores</h1>
              <p className="text-gray-600">{center.name}</p>
            </div>
          </div>
          {puedeGestionar && (
            <button type="button" onClick={openCreate} className="bg-orange-600 text-white px-4 py-2 rounded-md hover:bg-orange-700">+ Nuevo Entrenador</button>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <p className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        {showForm && (
          <form onSubmit={handleSubmit} className="mb-8 bg-white rounded-lg shadow p-6 space-y-4">
            <h2 className="text-lg font-semibold text-gray-900">{editingId ? 'Editar entrenador' : 'Nuevo entrenador'}</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <label className="block text-sm font-medium text-gray-700">Nombre
                <input required value={form.nombre} onChange={e => setForm({ ...form, nombre: e.target.value })} placeholder="Ej: Carolina Restrepo" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
              </label>
              <label className="block text-sm font-medium text-gray-700">Teléfono
                <input required type="tel" value={form.telefono} onChange={e => setForm({ ...form, telefono: e.target.value })} placeholder="Ej: 300 123 4567" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
              </label>
              <label className="block text-sm font-medium text-gray-700">Correo (opcional)
                <input type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="nombre@correo.com" className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
              </label>
            </div>
            <label className="block text-sm font-medium text-gray-700">Notas (opcional)
              <textarea value={form.notas} onChange={e => setForm({ ...form, notas: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
            </label>
            <div className="flex gap-3">
              <button type="submit" disabled={saving} className="bg-orange-600 text-white px-4 py-2 rounded-md hover:bg-orange-700 disabled:opacity-60">{saving ? 'Guardando...' : 'Guardar'}</button>
              <button type="button" onClick={() => setShowForm(false)} className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200">Cancelar</button>
            </div>
          </form>
        )}

        {entrenadores.length === 0 ? (
          <div className="text-center py-12">
            <h3 className="text-lg font-medium text-gray-900 mb-2">No hay entrenadores en el directorio</h3>
            {puedeGestionar && (
              <button type="button" onClick={openCreate} className="bg-orange-600 text-white px-4 py-2 rounded-md hover:bg-orange-700">Agregar el primero</button>
            )}
          </div>
        ) : (
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Nombre</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Teléfono</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Correo</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Estado</th>
                  {puedeGestionar && <th className="px-6 py-3" />}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {entrenadores.map(entrenador => (
                  <tr key={entrenador.id} className={entrenador.activo ? '' : 'text-gray-400'}>
                    <td className="px-6 py-4">
                      <p className="font-medium">{entrenador.nombre}</p>
                      {entrenador.notas && <p className="text-sm text-gray-500">{entrenador.notas}</p>}
                    </td>
                    <td className="px-6 py-4">{entrenador.telefono}</td>
                    <td className="px-6 py-4">{entrenador.email || '—'}</td>
                    <td className="px-6 py-4">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${entrenador.activo ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-600'}`}>
                        {entrenador.activo ? 'Activo' : 'Inactivo'}
                      </span>
                    </td>
                    {puedeGestionar && (
                      <td className="px-6 py-4 text-right space-x-2 whitespace-nowrap">
                        <button type="button" onClick={() => openEdit(entrenador)} className="text-blue-600 hover:underline text-sm">Editar</button>
                        <button type="button" onClick={() => cambiarActivo(entrenador)} className="text-gray-600 hover:underline text-sm">{entrenador.activo ? 'Desactivar' : 'Activar'}</button>
                        <button type="button" onClick={() => handleDelete(entrenador)} className="text-red-600 hover:underline text-sm">Eliminar</button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  )
}
