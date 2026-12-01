'use client'

import { FormEvent, useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Tenant } from '@/lib/api'
import { useSesionRequerida } from '@/lib/useSesion'

export default function CenterSettings() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ['ADMIN_CENTRO'] })
  const [center, setCenter] = useState<Tenant | null>(null)
  const [form, setForm] = useState({ name: '', description: '', email: '', phone: '', address: '', city: '' })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!slug || !sesion) return
    api.getTenants()
      .then(tenants => {
        const centerData = tenants.find(t => t.slug === slug)
        if (!centerData) throw new Error('Centro no encontrado')
        setCenter(centerData)
        setForm({
          name: centerData.name,
          description: centerData.description,
          email: centerData.email,
          phone: centerData.phone,
          address: centerData.address,
          city: centerData.city,
        })
      })
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar el centro'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!center) return
    setSaving(true)
    setError(null)
    setMessage(null)
    try {
      const updated = await api.updateTenant(center.id, form)
      setCenter(updated)
      setMessage('Cambios guardados')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando configuración...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-3xl mx-auto px-4 py-6 flex items-center space-x-4">
          <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
          <h1 className="text-3xl font-bold text-gray-900">Configuración</h1>
        </div>
      </header>
      <main className="max-w-3xl mx-auto px-4 py-8">
        <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow p-6 space-y-4">
          {message && <p className="rounded-md bg-green-50 px-4 py-3 text-sm text-green-700">{message}</p>}
          {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
          <label className="block text-sm font-medium text-gray-700">Nombre
            <input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
          </label>
          <label className="block text-sm font-medium text-gray-700">Descripción
            <textarea required value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
          </label>
          <label className="block text-sm font-medium text-gray-700">Email
            <input required type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
          </label>
          <label className="block text-sm font-medium text-gray-700">Teléfono
            <input required value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
          </label>
          <label className="block text-sm font-medium text-gray-700">Dirección
            <input required value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
          </label>
          <label className="block text-sm font-medium text-gray-700">Ciudad
            <input required value={form.city} onChange={e => setForm({ ...form, city: e.target.value })} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" />
          </label>
          <button type="submit" disabled={saving} className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 disabled:opacity-60">
            {saving ? 'Guardando...' : 'Guardar cambios'}
          </button>
        </form>
      </main>
    </div>
  )
}
