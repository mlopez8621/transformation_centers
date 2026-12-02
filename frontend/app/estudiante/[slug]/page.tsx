'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import CambiarClave from '@/components/CambiarClave'
import { api, ESTADOS_PAGO, InicioEstudiante, LlamadaDelEstudiante, NIVELES, PIEZAS_AVANZADO } from '@/lib/api'
import { auth } from '@/lib/auth'
import { diaCalendario, diaEnBogota, fecha, hora, pesos } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

function TarjetaLlamada({ llamada }: Readonly<{ llamada: LlamadaDelEstudiante }>) {
  return (
    <li className="rounded-xl bg-white shadow p-4 space-y-1">
      <p className="text-lg font-semibold text-gray-900">{diaCalendario(diaEnBogota(llamada.fecha_hora))} · {hora(llamada.fecha_hora)}</p>
      <p className="text-sm text-gray-600">{llamada.course_name}</p>
      {llamada.staff && (
        <p className="text-sm">
          Llama a <span className="font-medium">{llamada.staff.nombre}</span>
          {llamada.staff.celular && (
            <a href={`tel:${llamada.staff.celular}`} className="ml-2 inline-block rounded-full bg-indigo-600 px-3 py-1 text-white">Llamar</a>
          )}
        </p>
      )}
    </li>
  )
}

export default function InicioDelEstudiante() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ['ESTUDIANTE'] })

  const [datos, setDatos] = useState<InicioEstudiante | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [sinLeer, setSinLeer] = useState(0)
  useEffect(() => {
    if (!slug || !sesion) return
    api.getInicioEstudiante(slug)
      .then(setDatos)
      .catch(err => setError(err instanceof Error ? err.message : 'No se pudo cargar tu información'))
    api.getConversaciones(slug)
      .then(lista => setSinLeer(lista.reduce((total, c) => total + c.sin_leer, 0)))
      .catch(() => setSinLeer(0))
  }, [slug, sesion])

  if (!sesion || (!datos && !error)) return <div className="min-h-screen bg-indigo-50 flex items-center justify-center"><p>Cargando...</p></div>

  const otrosCentros = sesion.membresias.filter(m => m.rol === 'ESTUDIANTE' && m.centro_slug !== slug)
  return (
    <div className="min-h-screen bg-indigo-50">
      <header className="bg-indigo-700 text-white px-4 pt-6 pb-8">
        <div className="max-w-md mx-auto flex items-start justify-between gap-4">
          <div>
            <p className="text-sm text-indigo-200">{datos?.centro}</p>
            <h1 className="text-2xl font-bold">Hola, {datos?.nombre.split(' ')[0] || 'bienvenido'}</h1>
          </div>
          <button type="button" onClick={() => { auth.logout(); router.replace('/login') }} className="text-sm text-indigo-100 underline">Salir</button>
        </div>
      </header>

      <main className="max-w-md mx-auto px-4 -mt-4 pb-10 space-y-6">
        {error && <p className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

        {datos && (
          <>
            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-gray-900">Tus próximas llamadas</h2>
              {datos.proximas_llamadas.length === 0 ? (
                <p className="rounded-xl bg-white shadow p-4 text-gray-600">No tienes llamadas pendientes.</p>
              ) : (
                <ul className="space-y-3">{datos.proximas_llamadas.map(l => <TarjetaLlamada key={l.id} llamada={l} />)}</ul>
              )}
              {datos.llamadas_recientes.length > 0 && (
                <details className="rounded-xl bg-white shadow p-4 text-sm">
                  <summary className="cursor-pointer font-medium text-gray-700">Llamadas anteriores</summary>
                  <ul className="mt-2 divide-y">
                    {datos.llamadas_recientes.map(l => (
                      <li key={l.id} className="py-2 flex justify-between">
                        <span>{fecha(l.fecha_hora)} · {hora(l.fecha_hora)}</span>
                        <span className={l.estado === 'REALIZADA' ? 'text-green-700' : 'text-red-700'}>{l.estado_nombre}</span>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </section>

            <button type="button" onClick={() => router.push(`/estudiante/${slug}/mensajes`)} className="w-full rounded-xl bg-white shadow p-4 text-left flex items-center justify-between">
              <span>
                <span className="block text-lg font-semibold text-gray-900">Mensajes</span>
                <span className="text-sm text-gray-600">Con tu staff y tu grupo →</span>
              </span>
              {sinLeer > 0 && <span className="rounded-full bg-indigo-600 px-3 py-1 text-sm font-semibold text-white">{sinLeer}</span>}
            </button>

            <button type="button" onClick={() => router.push(`/estudiante/${slug}/rueda`)} className="w-full rounded-xl bg-white shadow p-4 text-left">
              <span className="block text-lg font-semibold text-gray-900">Tu rueda de la vida</span>
              <span className="text-sm text-gray-600">Tu cometa y tu carta de logros →</span>
            </button>

            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-gray-900">Tus entrenamientos</h2>
              {datos.inscripciones.length === 0 && <p className="rounded-xl bg-white shadow p-4 text-gray-600">Aún no tienes inscripciones.</p>}
              {datos.inscripciones.map(i => (
                <article key={i.id} className="rounded-xl bg-white shadow p-4 space-y-1">
                  <p className="font-semibold text-gray-900">{i.course_name}</p>
                  <p className="text-sm text-gray-600">{NIVELES[i.nivel]} · {fecha(i.start_date)}</p>
                  <p className="text-sm">
                    {ESTADOS_PAGO[i.estado_pago]}
                    {i.saldo > 0 && <span className="text-amber-700"> · te falta {pesos(i.saldo)}</span>}
                  </p>
                  {i.staff && <p className="text-sm text-gray-600">{i.nivel === 'PL' ? 'Tu senior' : 'Tu staff'}: {i.staff.nombre}</p>}
                  {i.piezas && (
                    <details className="pt-2 text-sm">
                      <summary className="cursor-pointer font-medium text-indigo-700">Tus piezas del Avanzado</summary>
                      <dl className="mt-2 space-y-2">
                        {PIEZAS_AVANZADO.filter(([campo]) => i.piezas?.[campo]).map(([campo, etiqueta]) => (
                          <div key={campo}>
                            <dt className="text-xs font-medium text-gray-500">{etiqueta}</dt>
                            <dd className="whitespace-pre-line text-gray-800">{i.piezas?.[campo]}</dd>
                          </div>
                        ))}
                      </dl>
                    </details>
                  )}
                </article>
              ))}
            </section>
          </>
        )}

        {otrosCentros.length > 0 && (
          <section className="rounded-xl bg-white shadow p-4 text-sm space-y-2">
            <p className="font-medium text-gray-700">También estás en</p>
            {otrosCentros.map(m => (
              <button key={m.centro_slug} type="button" onClick={() => router.push(`/estudiante/${m.centro_slug}`)} className="block text-indigo-700 underline">{m.centro_nombre}</button>
            ))}
          </section>
        )}

        <section className="rounded-xl bg-white shadow p-4">
          <CambiarClave />
        </section>
      </main>
    </div>
  )
}
