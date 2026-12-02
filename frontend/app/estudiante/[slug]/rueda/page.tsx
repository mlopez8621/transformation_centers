'use client'

import { useParams, useRouter } from 'next/navigation'
import RuedaDeLaVida from '@/components/RuedaDeLaVida'
import { useSesionRequerida } from '@/lib/useSesion'

export default function RuedaDelEstudiante() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ['ESTUDIANTE'] })

  if (!sesion) return <div className="min-h-screen bg-indigo-50 flex items-center justify-center"><p>Cargando...</p></div>

  return (
    <div className="min-h-screen bg-indigo-50">
      <header className="bg-indigo-700 text-white px-4 py-5">
        <div className="max-w-md mx-auto flex items-center gap-3">
          <button type="button" onClick={() => router.push(`/estudiante/${slug}`)} className="text-indigo-100">←</button>
          <h1 className="text-xl font-bold">Tu rueda de la vida</h1>
        </div>
      </header>
      <main className="max-w-md mx-auto px-4 py-6">
        <div className="rounded-xl bg-white shadow p-4">
          <RuedaDeLaVida centro={slug} />
        </div>
      </main>
    </div>
  )
}
