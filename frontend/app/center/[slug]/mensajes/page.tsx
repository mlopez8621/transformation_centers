'use client'

import { useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Chat from '@/components/Chat'
import { auth, ROLES_ACOMPANANTE, ROLES_PANEL_CENTRO, ROLES_SEGUIMIENTO } from '@/lib/auth'
import { useSesionRequerida } from '@/lib/useSesion'

export default function CenterMensajes() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug, roles: ROLES_SEGUIMIENTO })
  const esAdmin = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO'])))
  const veePanel = Boolean(sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ROLES_PANEL_CENTRO)))
  const esDirector = Boolean(sesion && auth.tieneRol(sesion, slug, ['DIRECTOR']))
  const acompana = Boolean(sesion && auth.tieneRol(sesion, slug, ROLES_ACOMPANANTE))
  const [elegido, setTodas] = useState<boolean | null>(null)
  const todas = elegido ?? (esDirector && !esAdmin && !acompana)

  if (!sesion) return <div className="min-h-screen bg-gray-50 flex items-center justify-center"><p>Cargando...</p></div>

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-3xl mx-auto px-4 py-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-4">
            <button type="button" onClick={() => router.push(veePanel ? `/center/${slug}/dashboard` : `/center/${slug}/mi-grupo`)} className="text-gray-500 hover:text-gray-700">← Volver</button>
            <h1 className="text-3xl font-bold text-gray-900">Mensajes</h1>
          </div>
          {(esAdmin || esDirector) && (
            <label className="flex items-center gap-2 text-sm text-gray-700">
              <input type="checkbox" checked={todas} onChange={e => setTodas(e.target.checked)} />
              {esAdmin ? 'Revisar todas las del centro' : 'Revisar las de las ediciones que dirijo'}
            </label>
          )}
        </div>
      </header>
      <main className="max-w-3xl mx-auto px-4 py-6">
        <Chat key={String(todas)} centro={slug} todas={todas} />
      </main>
    </div>
  )
}
