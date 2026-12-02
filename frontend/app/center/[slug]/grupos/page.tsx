'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { api, Course, EstudianteGrupo, GruposEdicion, Tenant } from '@/lib/api'
import { auth } from '@/lib/auth'
import { useSesionRequerida } from '@/lib/useSesion'

function edicionPorDefecto(ediciones: Course[]) {
  const ahora = new Date()
  const vigentes = ediciones
    .filter(e => new Date(e.end_date) >= ahora)
    .sort((a, b) => new Date(a.start_date).getTime() - new Date(b.start_date).getTime())
  return String((vigentes[0] ?? ediciones[0])?.id ?? '')
}

export default function CenterGrupos() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const esAdmin = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO'])))
  const esDirector = Boolean(sesion && auth.tieneRol(sesion, slug, ['DIRECTOR']))

  const [center, setCenter] = useState<Tenant | null>(null)
  const [ediciones, setEdiciones] = useState<Course[]>([])
  const [edicion, setEdicion] = useState('')
  const [datos, setDatos] = useState<GruposEdicion | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!slug || !sesion) return
    const cargar = async () => {
      const [tenants, cursos] = await Promise.all([api.getTenants(), api.getCourses(slug)])
      const centerData = tenants.find(t => t.slug === slug)
      if (!centerData) throw new Error('Centro no encontrado')
      setCenter(centerData)
      setEdiciones(cursos)
      const dirigidas = cursos.filter(c => esDirector && c.director === sesion.usuario.id)
      setEdicion(edicionPorDefecto(dirigidas.length > 0 ? dirigidas : cursos))
    }
    cargar()
      .catch(err => setError(err instanceof Error ? err.message : 'Error al cargar los datos'))
      .finally(() => setLoading(false))
  }, [slug, sesion, esDirector])

  useEffect(() => {
    if (!edicion) return
    setDatos(null)
    api.getGrupos(slug, edicion)
      .then(setDatos)
      .catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar los grupos'))
  }, [slug, edicion])

  const guardar = async (accion: () => Promise<GruposEdicion>) => {
    setSaving(true)
    setError(null)
    try {
      setDatos(await accion())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar el cambio')
    } finally {
      setSaving(false)
    }
  }

  const mover = (estudiante: EstudianteGrupo, staff: string) =>
    guardar(() => api.asignarStaff(slug, edicion, [estudiante.inscripcion], staff ? Number(staff) : null))

  const repartir = () => {
    if (!datos) return
    guardar(() => api.repartirStaff(slug, edicion, datos.grupos.map(g => g.staff)))
  }

  if (loading) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando grupos...</p></div>
  if (!center) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>{error || 'Centro no encontrado'}</p></div>

  const quien = datos?.rol_nombre.toLowerCase() ?? 'staff'
  const seleccionada = ediciones.find(e => String(e.id) === edicion)
  const puedeGestionar = esAdmin || Boolean(esDirector && seleccionada && seleccionada.director === sesion?.usuario.id)

  const tarjeta = (estudiante: EstudianteGrupo) => (
    <li key={estudiante.inscripcion} className="py-2 space-y-1">
      <p className="text-sm font-medium text-gray-900">{estudiante.nombre}</p>
      <p className="text-xs text-gray-500">
        {estudiante.dias_cerrados > 0 && `faltó ${estudiante.dias_faltados}/${estudiante.dias_cerrados} · `}
        {estudiante.notas} notas{estudiante.faltas > 0 && ` · ${estudiante.faltas} faltas`}
      </p>
      {puedeGestionar && datos && (
        <select
          aria-label={`${datos.rol_nombre} de ${estudiante.nombre}`}
          value={estudiante.staff && datos.grupos.some(g => g.staff === estudiante.staff) ? String(estudiante.staff) : ''}
          disabled={saving}
          onChange={e => void mover(estudiante, e.target.value)}
          className="w-full rounded-md border border-gray-300 px-2 py-1 text-xs"
        >
          <option value="">Sin {quien}</option>
          {datos.grupos.map(g => <option key={g.staff} value={String(g.staff)}>{g.nombre}</option>)}
        </select>
      )}
    </li>
  )

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex items-center space-x-4">
          <button type="button" onClick={() => router.push(`/center/${slug}/dashboard`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Grupos</h1>
            <p className="text-gray-600">{center.name} · a quién acompaña cada staff (Básico y Avanzado) o senior (Programa de Liderazgo)</p>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {error && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        <div className="flex flex-wrap items-center gap-4 text-sm">
          <label className="flex items-center gap-2 text-gray-700">Edición
            <select value={edicion} onChange={e => setEdicion(e.target.value)} className="rounded-md border border-gray-300 px-3 py-2">
              {ediciones.map(e => <option key={e.id} value={String(e.id)}>{e.name}</option>)}
            </select>
          </label>
          {seleccionada && <span className="text-gray-600">Director: {seleccionada.director_nombre || 'sin asignar'}</span>}
          {puedeGestionar && datos && datos.sin_asignar.length > 0 && datos.grupos.length > 0 && (
            <button type="button" disabled={saving} onClick={repartir} className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:opacity-60">
              Repartir {datos.sin_asignar.length} sin {quien}
            </button>
          )}
        </div>

        {!datos ? (
          <p className="text-gray-500">{ediciones.length === 0 ? 'No hay ediciones todavía.' : 'Cargando...'}</p>
        ) : (
          <>
            {datos.grupos.length === 0 && (
              <p className="rounded-md bg-amber-50 px-4 py-3 text-sm text-amber-800">
                El centro no tiene {quien} activo para esta edición ({datos.nivel === 'PL' ? 'el Programa de Liderazgo lo acompaña un senior' : 'al Básico y al Avanzado los acompaña un staff'}).
                {esAdmin && <> Créalo en <button type="button" onClick={() => router.push(`/center/${slug}/equipo`)} className="font-medium underline">Equipo del centro</button>.</>}
              </p>
            )}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <section className="bg-white rounded-lg shadow p-4 border-t-4 border-gray-300">
                <h2 className="font-semibold text-gray-900">Sin {quien} <span className="text-gray-500 font-normal">({datos.sin_asignar.length})</span></h2>
                {datos.sin_asignar.length === 0
                  ? <p className="mt-2 text-sm text-green-700">Todos tienen {quien}.</p>
                  : <ul className="mt-2 divide-y">{datos.sin_asignar.map(tarjeta)}</ul>}
              </section>
              {datos.grupos.map(grupo => (
                <section key={grupo.staff} className="bg-white rounded-lg shadow p-4 border-t-4 border-indigo-400">
                  <h2 className="font-semibold text-gray-900">{grupo.nombre} <span className="text-gray-500 font-normal">({grupo.estudiantes.length})</span></h2>
                  <p className="text-xs text-gray-500">{grupo.email}</p>
                  {grupo.estudiantes.length === 0
                    ? <p className="mt-2 text-sm text-gray-500">Sin estudiantes.</p>
                    : <ul className="mt-2 divide-y">{grupo.estudiantes.map(tarjeta)}</ul>}
                </section>
              ))}
            </div>
          </>
        )}
      </main>
    </div>
  )
}
