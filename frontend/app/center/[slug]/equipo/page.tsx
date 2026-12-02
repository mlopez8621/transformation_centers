'use client'

import { FormEvent, useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Miembro, ROLES_DEL_EQUIPO, RolDelEquipo, Tenant } from '@/lib/api'
import { useSesionRequerida } from '@/lib/useSesion'

const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2'

const formVacio = { first_name: '', last_name: '', email: '', celular: '', roles: [] as RolDelEquipo[] }

const nombreDeRol = Object.fromEntries(ROLES_DEL_EQUIPO.map(([rol, nombre]) => [rol, nombre])) as Record<RolDelEquipo, string>

interface Acceso {
  nombre: string
  email: string
  clave: string | null
}

export default function CenterEquipo() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ['ADMIN_CENTRO'] })

  const [center, setCenter] = useState<Tenant | null>(null)
  const [miembros, setMiembros] = useState<Miembro[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [mostrarForm, setMostrarForm] = useState(false)
  const [editando, setEditando] = useState<Miembro | null>(null)
  const [form, setForm] = useState(formVacio)
  const [acceso, setAcceso] = useState<Acceso | null>(null)

  const cargar = async () => setMiembros(await api.getMiembros(slug))

  useEffect(() => {
    if (!slug || !sesion) return
    const inicio = async () => {
      const [tenants] = await Promise.all([api.getTenants(), cargar()])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
    }
    inicio()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar el equipo'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  const ejecutar = async (accion: () => Promise<void>) => {
    setSaving(true)
    setError(null)
    try {
      await accion()
      await cargar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar el cambio')
    } finally {
      setSaving(false)
    }
  }

  const abrirNuevo = () => {
    setEditando(null)
    setForm(formVacio)
    setMostrarForm(true)
    setAcceso(null)
  }

  const abrirEdicion = (miembro: Miembro) => {
    setEditando(miembro)
    setForm({ first_name: miembro.first_name, last_name: miembro.last_name, email: miembro.email, celular: miembro.celular, roles: miembro.roles })
    setMostrarForm(true)
    setAcceso(null)
  }

  const alternarRol = (rol: RolDelEquipo) => setForm(actual => ({
    ...actual,
    roles: actual.roles.includes(rol) ? actual.roles.filter(r => r !== rol) : [...actual.roles, rol],
  }))

  const guardar = (event: FormEvent) => {
    event.preventDefault()
    void ejecutar(async () => {
      if (editando) {
        const datos = editando.puede_cambiar_clave
          ? { first_name: form.first_name, last_name: form.last_name, celular: form.celular, roles: form.roles }
          : { roles: form.roles }
        await api.updateMiembro(slug, editando.id, datos)
      } else {
        const creado = await api.createMiembro(slug, form)
        setAcceso({ nombre: `${creado.first_name} ${creado.last_name}`.trim(), email: creado.email, clave: creado.clave })
      }
      setMostrarForm(false)
      setEditando(null)
      setForm(formVacio)
    })
  }

  const quitarAcceso = (miembro: Miembro) => {
    if (!window.confirm(`¿Quitarle a ${miembro.first_name} sus roles en el centro? Su historial se conserva.`)) return
    void ejecutar(async () => { await api.updateMiembro(slug, miembro.id, { roles: [] }) })
  }

  const nuevaClave = (miembro: Miembro) => {
    if (!window.confirm(`¿Generar una contraseña nueva para ${miembro.first_name}? La anterior deja de servir.`)) return
    void ejecutar(async () => {
      const { email, clave } = await api.nuevaClaveMiembro(slug, miembro.id)
      setAcceso({ nombre: `${miembro.first_name} ${miembro.last_name}`.trim(), email, clave })
    })
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando equipo...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  const datosBloqueados = Boolean(editando && !editando.puede_cambiar_clave)

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Equipo del centro</h1>
              <p className="text-gray-600">{center.name} · oficina, staff (Básico y Avanzado) y senior (Programa de Liderazgo)</p>
            </div>
          </div>
          <button type="button" onClick={abrirNuevo} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700">+ Agregar persona</button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        {acceso && (
          acceso.clave ? (
            <p className="rounded-md bg-green-50 px-4 py-3 text-sm text-green-800">
              {acceso.nombre} · Correo: <strong>{acceso.email}</strong> · Contraseña: <strong className="font-mono">{acceso.clave}</strong>
              <span className="block text-xs text-green-700">Entrégasela ahora: no se vuelve a mostrar. Al entrar puede cambiarla en «Cambiar mi contraseña».</span>
            </p>
          ) : (
            <p className="rounded-md bg-blue-50 px-4 py-3 text-sm text-blue-800">
              {acceso.nombre} ya tenía cuenta con <strong>{acceso.email}</strong>: entra con su contraseña de siempre.
            </p>
          )
        )}

        {mostrarForm && (
          <form onSubmit={guardar} className="bg-white rounded-lg shadow p-6 space-y-4">
            <h2 className="text-lg font-semibold text-gray-900">{editando ? `Editar a ${editando.first_name}` : 'Agregar persona al equipo'}</h2>
            {datosBloqueados && (
              <p className="text-sm text-gray-600">Esta cuenta también se usa fuera de este centro o lo administra: aquí solo cambias sus roles.</p>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <label className="block text-sm font-medium text-gray-700">Nombre
                <input required disabled={datosBloqueados} value={form.first_name} onChange={e => setForm({ ...form, first_name: e.target.value })} className={campo} />
              </label>
              <label className="block text-sm font-medium text-gray-700">Apellido
                <input disabled={datosBloqueados} value={form.last_name} onChange={e => setForm({ ...form, last_name: e.target.value })} className={campo} />
              </label>
              <label className="block text-sm font-medium text-gray-700">Correo (con él entra)
                <input required type="email" disabled={Boolean(editando)} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="nombre@correo.com" className={campo} />
              </label>
              <label className="block text-sm font-medium text-gray-700">Celular
                <input type="tel" disabled={datosBloqueados} value={form.celular} onChange={e => setForm({ ...form, celular: e.target.value })} placeholder="Ej: 300 123 4567" className={campo} />
              </label>
            </div>
            <fieldset className="space-y-2">
              <legend className="text-sm font-medium text-gray-700">Roles</legend>
              {ROLES_DEL_EQUIPO.map(([rol, nombre, descripcion]) => (
                <label key={rol} className="flex items-start gap-2 text-sm">
                  <input type="checkbox" checked={form.roles.includes(rol)} onChange={() => alternarRol(rol)} className="mt-1" />
                  <span><span className="font-medium text-gray-900">{nombre}</span> <span className="text-gray-500">· {descripcion}</span></span>
                </label>
              ))}
            </fieldset>
            <div className="flex gap-3">
              <button type="submit" disabled={saving || (!editando && form.roles.length === 0)} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60">
                {saving ? 'Guardando...' : editando ? 'Guardar' : 'Crear y generar contraseña'}
              </button>
              <button type="button" onClick={() => setMostrarForm(false)} className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200">Cancelar</button>
            </div>
          </form>
        )}

        <div className="bg-white rounded-lg shadow overflow-hidden">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Persona</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Celular</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Roles</th>
                <th className="px-6 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {miembros.map(miembro => {
                const sinAcceso = !miembro.es_admin && miembro.roles.length === 0
                return (
                  <tr key={miembro.id} className={sinAcceso ? 'text-gray-400' : ''}>
                    <td className="px-6 py-4">
                      <p className="font-medium">{`${miembro.first_name} ${miembro.last_name}`.trim() || miembro.email}</p>
                      <p className="text-sm text-gray-500">{miembro.email}</p>
                    </td>
                    <td className="px-6 py-4">{miembro.celular || '—'}</td>
                    <td className="px-6 py-4 space-x-1">
                      {miembro.es_admin && <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-amber-100 text-amber-800">Administrador</span>}
                      {miembro.roles.map(rol => (
                        <span key={rol} className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-indigo-100 text-indigo-800">{nombreDeRol[rol]}</span>
                      ))}
                      {sinAcceso && <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-600">Sin acceso</span>}
                    </td>
                    <td className="px-6 py-4 text-right space-x-3 whitespace-nowrap text-sm">
                      <button type="button" disabled={saving} onClick={() => abrirEdicion(miembro)} className="text-blue-600 hover:underline">Editar</button>
                      {miembro.puede_cambiar_clave && miembro.roles.length > 0 && (
                        <button type="button" disabled={saving} onClick={() => nuevaClave(miembro)} className="text-gray-700 hover:underline">Nueva contraseña</button>
                      )}
                      {miembro.roles.length > 0 && (
                        <button type="button" disabled={saving} onClick={() => quitarAcceso(miembro)} className="text-red-600 hover:underline">Quitar roles</button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  )
}
