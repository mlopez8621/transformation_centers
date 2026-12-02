'use client'

import { FormEvent, useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, EquipoPL, EstudianteGrupo, Fundacion, Legado, RecaudoLegado } from '@/lib/api'
import { auth, ROLES_ACOMPANANTE, ROLES_OFICINA } from '@/lib/auth'
import { diaEnBogota, fecha, pesos } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

const campo = 'mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm'
const boton = 'bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60 text-sm'

function Recaudos({ centro, legado, puedeRegistrar, onCambio }: Readonly<{
  centro: string
  legado: Legado
  puedeRegistrar: boolean
  onCambio: () => Promise<void>
}>) {
  const [recaudos, setRecaudos] = useState<RecaudoLegado[]>([])
  const vacio = { valor: '', fecha: diaEnBogota(), nota: '' }
  const [form, setForm] = useState(vacio)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const cargar = async () => setRecaudos(await api.getRecaudos(centro, legado.id))

  useEffect(() => {
    cargar().catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar los recaudos'))
  }, [legado.id])

  const ejecutar = async (accion: () => Promise<unknown>) => {
    setSaving(true)
    setError(null)
    try {
      await accion()
      await Promise.all([cargar(), onCambio()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar el recaudo')
    } finally {
      setSaving(false)
    }
  }

  const registrar = (event: FormEvent) => {
    event.preventDefault()
    void ejecutar(async () => {
      await api.createRecaudo(centro, { legado: legado.id, valor: Number(form.valor), fecha: form.fecha, nota: form.nota })
      setForm(vacio)
    })
  }

  return (
    <div className="space-y-3">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {recaudos.length === 0 ? (
        <p className="text-sm text-gray-500">Sin recaudos todavía.</p>
      ) : (
        <ul className="divide-y divide-gray-200 text-sm">
          {recaudos.map(r => (
            <li key={r.id} className="py-2 flex justify-between gap-4">
              <span>
                <span className="font-medium">{pesos(r.valor)}</span> · {fecha(`${r.fecha}T12:00:00-05:00`)}
                {r.nota && <span className="text-gray-600"> · {r.nota}</span>}
                <span className="text-xs text-gray-400"> · {r.registrado_por_nombre ?? '—'}</span>
              </span>
              {puedeRegistrar && (
                <button type="button" disabled={saving} onClick={() => window.confirm('¿Eliminar este recaudo?') && void ejecutar(() => api.deleteRecaudo(centro, r.id))} className="text-xs text-red-600 hover:underline">Eliminar</button>
              )}
            </li>
          ))}
        </ul>
      )}
      {puedeRegistrar && (
        <form onSubmit={registrar} className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <label className="block text-xs font-medium text-gray-700">Valor (COP)
            <input required type="number" min={1} value={form.valor} onChange={e => setForm({ ...form, valor: e.target.value })} className={campo} />
          </label>
          <label className="block text-xs font-medium text-gray-700">Fecha
            <input required type="date" max={diaEnBogota()} value={form.fecha} onChange={e => setForm({ ...form, fecha: e.target.value })} className={campo} />
          </label>
          <label className="block text-xs font-medium text-gray-700">Nota
            <input value={form.nota} onChange={e => setForm({ ...form, nota: e.target.value })} className={campo} />
          </label>
          <button type="submit" disabled={saving} className={boton}>Registrar recaudo</button>
        </form>
      )}
    </div>
  )
}

export default function CenterLegados() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ['ADMIN_CENTRO', ...ROLES_OFICINA, ...ROLES_ACOMPANANTE] })
  const esAdmin = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO'])))
  const puedeRegistrar = Boolean(sesion && (esAdmin || auth.tieneRol(sesion, slug, ROLES_OFICINA)))

  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [edicion, setEdicion] = useState('')
  const [fundaciones, setFundaciones] = useState<Fundacion[]>([])
  const [equipos, setEquipos] = useState<EquipoPL[]>([])
  const [legados, setLegados] = useState<Legado[]>([])
  const [estudiantes, setEstudiantes] = useState<EstudianteGrupo[]>([])
  const [equipoForm, setEquipoForm] = useState<{ id: number | null; nombre: string; integrantes: string[] }>({ id: null, nombre: '', integrantes: [] })
  const [legadoForm, setLegadoForm] = useState({ equipo: '', nombre: '', fundacion: '', descripcion: '' })
  const [fundacionForm, setFundacionForm] = useState({ nombre: '', descripcion: '', contacto_nombre: '', contacto_celular: '' })
  const [abierto, setAbierto] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const cargarFundaciones = async () => setFundaciones(await api.getFundaciones(slug))

  const cargarEdicion = async (curso: string) => {
    if (!curso) return
    const [nuevosEquipos, nuevosLegados, grupos] = await Promise.all([
      api.getEquiposPL(slug, curso), api.getLegados(slug, curso), api.getGrupos(slug, curso),
    ])
    setEquipos(nuevosEquipos)
    setLegados(nuevosLegados)
    setEstudiantes([...grupos.grupos.flatMap(g => g.estudiantes), ...grupos.sin_asignar].sort((a, b) => a.nombre.localeCompare(b.nombre)))
  }

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [cursos] = await Promise.all([api.getCourses(slug), cargarFundaciones()])
      const pl = cursos.filter(c => c.nivel === 'PL')
      setEdiciones(pl)
      setEdicion(String(pl[0]?.id ?? ''))
    }
    cargar().catch(err => setError(err instanceof Error ? err.message : 'No se pudo cargar'))
  }, [slug, sesion])

  useEffect(() => {
    cargarEdicion(edicion).catch(err => setError(err instanceof Error ? err.message : 'No se pudo cargar la edición'))
  }, [edicion])

  const ejecutar = async (accion: () => Promise<unknown>) => {
    setSaving(true)
    setError(null)
    try {
      await accion()
      await Promise.all([cargarEdicion(edicion), cargarFundaciones()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar')
    } finally {
      setSaving(false)
    }
  }

  const guardarEquipo = (event: FormEvent) => {
    event.preventDefault()
    void ejecutar(async () => {
      const { id, nombre, integrantes } = equipoForm
      if (id === null) await api.createEquipoPL(slug, { course: edicion, nombre, integrantes })
      else await api.updateEquipoPL(slug, id, { nombre, integrantes })
      setEquipoForm({ id: null, nombre: '', integrantes: [] })
    })
  }

  const crearLegado = (event: FormEvent) => {
    event.preventDefault()
    void ejecutar(async () => {
      await api.createLegado(slug, { ...legadoForm, equipo: Number(legadoForm.equipo), fundacion: Number(legadoForm.fundacion) })
      setLegadoForm({ equipo: legadoForm.equipo, nombre: '', fundacion: '', descripcion: '' })
    })
  }

  const crearFundacion = (event: FormEvent) => {
    event.preventDefault()
    void ejecutar(async () => {
      await api.createFundacion(slug, fundacionForm)
      setFundacionForm({ nombre: '', descripcion: '', contacto_nombre: '', contacto_celular: '' })
    })
  }

  const enOtroEquipo = (inscripcion: number | string) =>
    equipos.some(e => e.id !== equipoForm.id && e.integrantes_detalle.some(i => i.id === Number(inscripcion)))

  const alternarIntegrante = (inscripcion: string) => setEquipoForm(form => ({
    ...form,
    integrantes: form.integrantes.includes(inscripcion) ? form.integrantes.filter(i => i !== inscripcion) : [...form.integrantes, inscripcion],
  }))

  if (!sesion) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando...</p></div>

  const activas = fundaciones.filter(f => f.activa)

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex items-center space-x-4">
          <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Equipos y legados</h1>
            <p className="text-gray-600">Programa de Liderazgo: equipos, legados, fundaciones e inspiración recolectada</p>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        {ediciones.length === 0 ? (
          <p className="bg-white rounded-lg shadow p-6 text-gray-600">No hay ediciones del Programa de Liderazgo.</p>
        ) : (
          <>
            <label className="flex items-center gap-2 text-sm text-gray-700">Edición
              <select value={edicion} onChange={e => { setEdicion(e.target.value); setEquipoForm({ id: null, nombre: '', integrantes: [] }) }} className="rounded-md border border-gray-300 px-3 py-2">
                {ediciones.map(c => <option key={c.id} value={String(c.id)}>{c.name}</option>)}
              </select>
            </label>

            <section className="bg-white rounded-lg shadow p-6 space-y-4">
              <h2 className="text-lg font-semibold text-gray-900">Equipos</h2>
              {equipos.length === 0 && <p className="text-sm text-gray-500">Todavía no hay equipos en esta edición.</p>}
              <ul className="divide-y">
                {equipos.map(equipo => (
                  <li key={equipo.id} className="py-3 flex flex-wrap justify-between gap-4">
                    <div>
                      <p className="font-medium text-gray-900">{equipo.nombre}</p>
                      <p className="text-sm text-gray-600">{equipo.integrantes_detalle.map(i => i.nombre).join(', ') || 'Sin integrantes'}</p>
                    </div>
                    <div className="text-sm text-right space-y-1">
                      <p className="font-medium">{pesos(equipo.total_recaudado)}</p>
                      {esAdmin && (
                        <div className="space-x-3">
                          <button type="button" onClick={() => setEquipoForm({ id: equipo.id, nombre: equipo.nombre, integrantes: equipo.integrantes_detalle.map(i => String(i.id)) })} className="text-indigo-700 hover:underline">Editar</button>
                          <button type="button" disabled={saving} onClick={() => window.confirm(`¿Eliminar «${equipo.nombre}»?`) && void ejecutar(() => api.deleteEquipoPL(slug, equipo.id))} className="text-red-600 hover:underline">Eliminar</button>
                        </div>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
              {esAdmin && (
                <form onSubmit={guardarEquipo} className="space-y-3 border-t pt-4">
                  <label className="block text-xs font-medium text-gray-700">{equipoForm.id === null ? 'Nuevo equipo' : 'Editar equipo'}
                    <input required value={equipoForm.nombre} onChange={e => setEquipoForm({ ...equipoForm, nombre: e.target.value })} placeholder="lidera larum pl 5" className={campo} />
                  </label>
                  <fieldset className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-sm">
                    {estudiantes.map(e => {
                      const id = String(e.inscripcion)
                      const ocupado = enOtroEquipo(id)
                      return (
                        <label key={id} className={ocupado ? 'text-gray-400' : 'text-gray-800'}>
                          <input type="checkbox" disabled={ocupado} checked={equipoForm.integrantes.includes(id)} onChange={() => alternarIntegrante(id)} className="mr-2" />
                          {e.nombre}
                        </label>
                      )
                    })}
                  </fieldset>
                  <div className="flex gap-3">
                    <button type="submit" disabled={saving} className={boton}>{equipoForm.id === null ? 'Crear equipo' : 'Guardar equipo'}</button>
                    {equipoForm.id !== null && (
                      <button type="button" onClick={() => setEquipoForm({ id: null, nombre: '', integrantes: [] })} className="text-sm text-gray-600 hover:underline">Cancelar</button>
                    )}
                  </div>
                </form>
              )}
            </section>

            <section className="bg-white rounded-lg shadow p-6 space-y-4">
              <h2 className="text-lg font-semibold text-gray-900">Legados</h2>
              {legados.length === 0 && <p className="text-sm text-gray-500">Todavía no hay legados en esta edición.</p>}
              <ul className="divide-y">
                {legados.map(legado => (
                  <li key={legado.id} className="py-3 space-y-3">
                    <div className="flex flex-wrap justify-between gap-4">
                      <div>
                        <p className="font-medium text-gray-900">{legado.nombre}</p>
                        <p className="text-sm text-gray-600">{legado.equipo_nombre} · para {legado.fundacion_nombre}</p>
                        {legado.descripcion && <p className="text-sm text-gray-500 whitespace-pre-line">{legado.descripcion}</p>}
                      </div>
                      <div className="text-sm text-right space-y-1">
                        <p className="font-medium">{pesos(legado.total_recaudado)}</p>
                        <div className="space-x-3">
                          <button type="button" onClick={() => setAbierto(abierto === legado.id ? null : legado.id)} className="text-indigo-700 hover:underline">
                            {abierto === legado.id ? 'Cerrar recaudos' : 'Recaudos'}
                          </button>
                          {esAdmin && (
                            <button type="button" disabled={saving} onClick={() => window.confirm(`¿Eliminar «${legado.nombre}»?`) && void ejecutar(() => api.deleteLegado(slug, legado.id))} className="text-red-600 hover:underline">Eliminar</button>
                          )}
                        </div>
                      </div>
                    </div>
                    {abierto === legado.id && (
                      <div className="rounded-md bg-gray-50 p-4">
                        <Recaudos centro={slug} legado={legado} puedeRegistrar={puedeRegistrar} onCambio={async () => { await Promise.all([cargarEdicion(edicion), cargarFundaciones()]) }} />
                      </div>
                    )}
                  </li>
                ))}
              </ul>
              {esAdmin && equipos.length > 0 && (
                <form onSubmit={crearLegado} className="grid grid-cols-1 sm:grid-cols-3 gap-3 border-t pt-4">
                  <label className="block text-xs font-medium text-gray-700">Equipo
                    <select required value={legadoForm.equipo} onChange={e => setLegadoForm({ ...legadoForm, equipo: e.target.value })} className={campo}>
                      <option value="">Elige el equipo</option>
                      {equipos.map(e => <option key={e.id} value={e.id}>{e.nombre}</option>)}
                    </select>
                  </label>
                  <label className="block text-xs font-medium text-gray-700">Nombre del legado
                    <input required value={legadoForm.nombre} onChange={e => setLegadoForm({ ...legadoForm, nombre: e.target.value })} className={campo} />
                  </label>
                  <label className="block text-xs font-medium text-gray-700">Fundación
                    <select required value={legadoForm.fundacion} onChange={e => setLegadoForm({ ...legadoForm, fundacion: e.target.value })} className={campo}>
                      <option value="">Elige la fundación</option>
                      {activas.map(f => <option key={f.id} value={f.id}>{f.nombre}</option>)}
                    </select>
                  </label>
                  <label className="block text-xs font-medium text-gray-700 sm:col-span-3">Descripción
                    <textarea rows={2} value={legadoForm.descripcion} onChange={e => setLegadoForm({ ...legadoForm, descripcion: e.target.value })} className={campo} />
                  </label>
                  <div><button type="submit" disabled={saving} className={boton}>Crear legado</button></div>
                </form>
              )}
            </section>
          </>
        )}

        <section className="bg-white rounded-lg shadow p-6 space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">Fundaciones</h2>
          {fundaciones.length === 0 && <p className="text-sm text-gray-500">Todavía no hay fundaciones.</p>}
          <ul className="divide-y">
            {fundaciones.map(f => (
              <li key={f.id} className="py-3 flex flex-wrap justify-between gap-4">
                <div>
                  <p className={f.activa ? 'font-medium text-gray-900' : 'font-medium text-gray-400 line-through'}>{f.nombre}</p>
                  {f.descripcion && <p className="text-sm text-gray-600">{f.descripcion}</p>}
                  {(f.contacto_nombre || f.contacto_celular) && (
                    <p className="text-sm text-gray-600">
                      {f.contacto_nombre} {f.contacto_celular && <a href={`tel:${f.contacto_celular}`} className="text-indigo-700 hover:underline">{f.contacto_celular}</a>}
                    </p>
                  )}
                </div>
                <div className="text-sm text-right space-y-1">
                  <p className="font-medium">{pesos(f.total_recaudado)}</p>
                  {esAdmin && (
                    <button type="button" disabled={saving} onClick={() => void ejecutar(() => api.updateFundacion(slug, f.id, { activa: !f.activa }))} className="text-amber-700 hover:underline">
                      {f.activa ? 'Desactivar' : 'Activar'}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
          {esAdmin && (
            <form onSubmit={crearFundacion} className="grid grid-cols-1 sm:grid-cols-2 gap-3 border-t pt-4">
              <label className="block text-xs font-medium text-gray-700">Nombre
                <input required value={fundacionForm.nombre} onChange={e => setFundacionForm({ ...fundacionForm, nombre: e.target.value })} className={campo} />
              </label>
              <label className="block text-xs font-medium text-gray-700">A qué se dedica
                <input value={fundacionForm.descripcion} onChange={e => setFundacionForm({ ...fundacionForm, descripcion: e.target.value })} className={campo} />
              </label>
              <label className="block text-xs font-medium text-gray-700">Contacto
                <input value={fundacionForm.contacto_nombre} onChange={e => setFundacionForm({ ...fundacionForm, contacto_nombre: e.target.value })} className={campo} />
              </label>
              <label className="block text-xs font-medium text-gray-700">Celular del contacto
                <input value={fundacionForm.contacto_celular} onChange={e => setFundacionForm({ ...fundacionForm, contacto_celular: e.target.value })} className={campo} />
              </label>
              <div><button type="submit" disabled={saving} className={boton}>Agregar fundación</button></div>
            </form>
          )}
        </section>
      </main>
    </div>
  )
}
