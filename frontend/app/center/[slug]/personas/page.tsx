'use client'

import { useEffect, useState, FormEvent } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, ESTADOS_PAGO, ETAPAS, MOTIVOS, NIVELES, Persona, Tenant } from '@/lib/api'
import { auth } from '@/lib/auth'
import { fecha } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'
import LlamadasInvitacion from '@/components/LlamadasInvitacion'
import NotasObservador from '@/components/NotasObservador'
import RuedaDeLaVida from '@/components/RuedaDeLaVida'

const coloresEtapa = {
  ESTUDIANTE: 'bg-green-100 text-green-800',
  PROSPECTO: 'bg-amber-100 text-amber-800',
  EGRESADO: 'bg-blue-100 text-blue-800',
}

const emptyForm = {
  nombre: '',
  email: '',
  celular: '',
  documento: '',
  notas: '',
  angel_nombre: '',
  angel_celular: '',
}

const estados: Record<string, string> = {
  pending: 'Pendiente',
  approved: 'Aprobada',
  rejected: 'Rechazada',
  completed: 'Completada',
  dropped: 'Abandonó',
}

const formDe = (persona: Persona) => ({
  nombre: persona.nombre,
  email: persona.email,
  celular: persona.celular,
  documento: persona.documento,
  notas: persona.notas,
  angel_nombre: persona.angel_nombre,
  angel_celular: persona.angel_celular,
})

export default function CenterPersonas() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const esAdmin = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )

  const [center, setCenter] = useState<Tenant | null>(null)
  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [personas, setPersonas] = useState<Persona[]>([])
  const [texto, setTexto] = useState('')
  const [seleccionada, setSeleccionada] = useState<Persona | null>(null)
  const [creando, setCreando] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [acceso, setAcceso] = useState<{ persona: Persona['id']; email: string; clave: string } | null>(null)

  const generarAcceso = async (persona: Persona) => {
    if (!window.confirm(`¿Generar una contraseña nueva para ${persona.nombre}?`)) return
    setSaving(true)
    setError(null)
    try {
      setAcceso({ persona: persona.id, ...(await api.darAcceso(slug, persona.id)) })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo dar acceso')
    } finally {
      setSaving(false)
    }
  }

  const buscar = async (consulta: string) => {
    const lista = await api.getPersonas(slug, consulta)
    setPersonas(lista)
    return lista
  }

  const seleccionar = (persona: Persona) => {
    setSeleccionada(persona)
    setCreando(false)
    setForm(formDe(persona))
    setError(null)
  }

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [tenants, lista, cursos] = await Promise.all([api.getTenants(), buscar(''), api.getCourses(slug)])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
      setEdiciones(cursos)
      const id = new URLSearchParams(window.location.search).get('id')
      const inicial = lista.find(p => String(p.id) === id)
      if (inicial) seleccionar(inicial)
    }
    cargar()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion])

  const handleBuscar = (event: FormEvent) => {
    event.preventDefault()
    buscar(texto).catch(err => setError(err instanceof Error ? err.message : 'No se pudo buscar'))
  }

  const abrirNueva = () => {
    setSeleccionada(null)
    setCreando(true)
    setForm(emptyForm)
    setError(null)
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const guardada = seleccionada
        ? await api.updatePersona(slug, seleccionada.id, { ...form, email: undefined })
        : await api.createPersona(slug, form)
      await buscar(texto)
      seleccionar(guardada)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar la ficha')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando personas...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2'

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex justify-between items-center">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Personas</h1>
              <p className="text-gray-600">{center.name}</p>
            </div>
          </div>
          <button type="button" onClick={abrirNueva} className="bg-teal-600 text-white px-4 py-2 rounded-md hover:bg-teal-700">+ Nueva Persona</button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-1">
          <form onSubmit={handleBuscar} className="flex gap-2 mb-4">
            <input value={texto} onChange={e => setTexto(e.target.value)} placeholder="Nombre, correo, celular o ángel" className="flex-1 rounded-md border border-gray-300 px-3 py-2" />
            <button type="submit" className="bg-gray-800 text-white px-3 py-2 rounded-md hover:bg-gray-900">Buscar</button>
          </form>
          {personas.length === 0 ? (
            <p className="text-gray-500 text-sm">No hay personas{texto ? ' con esa búsqueda' : ''}.</p>
          ) : (
            <ul className="bg-white rounded-lg shadow divide-y">
              {personas.map(persona => (
                <li key={persona.id}>
                  <button
                    type="button"
                    onClick={() => seleccionar(persona)}
                    className={`w-full text-left px-4 py-3 hover:bg-gray-50 ${seleccionada?.id === persona.id ? 'bg-teal-50' : ''}`}
                  >
                    <p className="font-medium text-gray-900">
                      {persona.nombre}
                      <span className={`ml-2 inline-flex px-2 py-0.5 text-xs rounded-full ${coloresEtapa[persona.camino.etapa]}`}>{ETAPAS[persona.camino.etapa]}</span>
                    </p>
                    <p className="text-sm text-gray-500">{persona.celular || persona.email}</p>
                    <p className="text-xs text-gray-400">
                      {persona.inscripciones.length === 0
                        ? 'Sin inscripciones'
                        : persona.inscripciones.map(i => i.course_name).join(' · ')}
                    </p>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="lg:col-span-2">
          {error && <p className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
          {!seleccionada && !creando ? (
            <div className="bg-white rounded-lg shadow p-6 text-gray-500">Selecciona una persona para ver su ficha.</div>
          ) : (
            <div className="space-y-6">
              <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow p-6 space-y-4">
                <h2 className="text-lg font-semibold text-gray-900">{seleccionada ? 'Ficha de la persona' : 'Nueva persona'}</h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <label className="block text-sm font-medium text-gray-700">Nombre
                    <input required value={form.nombre} onChange={e => setForm({ ...form, nombre: e.target.value })} className={campo} />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Correo
                    <input required type="email" disabled={Boolean(seleccionada)} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} className={`${campo} disabled:bg-gray-100`} />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Celular
                    <input required type="tel" value={form.celular} onChange={e => setForm({ ...form, celular: e.target.value })} placeholder="Ej: 300 123 4567" className={campo} />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">Documento (opcional)
                    <input value={form.documento} onChange={e => setForm({ ...form, documento: e.target.value })} placeholder="Cédula" className={campo} />
                  </label>
                </div>
                <fieldset className="rounded-md border border-gray-200 p-4">
                  <legend className="px-1 text-sm font-medium text-gray-700">Ángel (quien la invitó)</legend>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <label className="block text-sm text-gray-700">Nombre
                      <input value={form.angel_nombre} onChange={e => setForm({ ...form, angel_nombre: e.target.value })} className={campo} />
                    </label>
                    <label className="block text-sm text-gray-700">Celular
                      <input type="tel" value={form.angel_celular} onChange={e => setForm({ ...form, angel_celular: e.target.value })} className={campo} />
                    </label>
                  </div>
                </fieldset>
                <label className="block text-sm font-medium text-gray-700">Notas (opcional)
                  <textarea value={form.notas} onChange={e => setForm({ ...form, notas: e.target.value })} className={campo} />
                </label>
                <button type="submit" disabled={saving} className="bg-teal-600 text-white px-4 py-2 rounded-md hover:bg-teal-700 disabled:opacity-60">
                  {saving ? 'Guardando...' : 'Guardar'}
                </button>
              </form>

              {seleccionada && (
                <div className="bg-white rounded-lg shadow p-6 space-y-3">
                  <h3 className="text-lg font-semibold text-gray-900">Acceso a su pantalla</h3>
                  <p className="text-sm text-gray-600">
                    Genera una contraseña para que entre desde el celular con su correo. Si ya tenía una, deja de servir.
                  </p>
                  {acceso?.persona === seleccionada.id ? (
                    <p className="rounded-md bg-green-50 px-4 py-3 text-sm text-green-800">
                      Correo: <strong>{acceso.email}</strong> · Contraseña: <strong className="font-mono">{acceso.clave}</strong>
                      <span className="block text-xs text-green-700">Entrégasela ahora: no se vuelve a mostrar.</span>
                    </p>
                  ) : (
                    <button type="button" disabled={saving} onClick={() => void generarAcceso(seleccionada)} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60 text-sm">
                      Dar acceso
                    </button>
                  )}
                </div>
              )}

              {seleccionada && (
                <div className="bg-white rounded-lg shadow p-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-1">Recorrido en el centro</h3>
                  <p className="text-sm text-gray-600 mb-4">
                    <span className={`inline-flex px-2 py-0.5 text-xs rounded-full ${coloresEtapa[seleccionada.camino.etapa]}`}>{ETAPAS[seleccionada.camino.etapa]}</span>
                    {seleccionada.camino.motivo && ` · ${MOTIVOS[seleccionada.camino.motivo]}`}
                    {seleccionada.camino.siguiente_nivel && ` · invitar a ${NIVELES[seleccionada.camino.siguiente_nivel]}`}
                  </p>
                  {seleccionada.inscripciones.length === 0 ? (
                    <p className="text-gray-500 text-sm">Todavía no se ha inscrito en ninguna edición.</p>
                  ) : (
                    <ul className="divide-y">
                      {seleccionada.inscripciones.map(inscripcion => (
                        <li key={inscripcion.id} className="py-3 flex justify-between">
                          <div>
                            <p className="font-medium text-gray-900">{inscripcion.course_name}</p>
                            <p className="text-sm text-gray-500">{NIVELES[inscripcion.nivel] ?? inscripcion.nivel} · inicia {fecha(inscripcion.start_date)}</p>
                          </div>
                          <div className="text-right text-sm">
                            <p className="text-gray-600">{estados[inscripcion.status] ?? inscripcion.status}</p>
                            <p className="text-gray-500">{ESTADOS_PAGO[inscripcion.estado_pago]}</p>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}

              {seleccionada && (
                <div className="bg-white rounded-lg shadow p-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">Llamadas de invitación</h3>
                  <LlamadasInvitacion
                    centro={slug}
                    persona={seleccionada.id}
                    ediciones={ediciones}
                    usuarioEmail={sesion?.usuario.email}
                    puedeEliminarTodas={esAdmin}
                  />
                </div>
              )}

              {seleccionada && esAdmin && (
                <div className="bg-white rounded-lg shadow p-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">Rueda de la vida</h3>
                  <RuedaDeLaVida centro={slug} persona={seleccionada.id} />
                </div>
              )}

              {seleccionada && esAdmin && (
                <div className="bg-white rounded-lg shadow p-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-1">Notas del observador</h3>
                  <p className="text-xs text-gray-500 mb-4">Las escribe el staff. La persona no las ve.</p>
                  <NotasObservador
                    centro={slug}
                    filtro={{ persona: seleccionada.id }}
                    inscripciones={seleccionada.inscripciones.filter(i => !['rejected', 'dropped'].includes(i.status))}
                    usuarioId={sesion?.usuario.id}
                    puedeEliminarTodas
                  />
                </div>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
