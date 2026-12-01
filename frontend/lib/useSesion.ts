'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { auth, ROLES_PANEL_CENTRO, Rol, Sesion } from './auth'

interface Requisitos {
  /** Centro al que pertenece la página. */
  slug?: string
  /** Roles que pueden ver la página en ese centro. El superadmin siempre puede. */
  roles?: Rol[]
  soloSuperadmin?: boolean
}

function autorizado(sesion: Sesion, { slug, roles = ROLES_PANEL_CENTRO, soloSuperadmin }: Requisitos) {
  if (sesion.usuario.es_superadmin) return true
  if (soloSuperadmin) return false
  return slug ? auth.tieneRol(sesion, slug, roles) : true
}

/**
 * Devuelve la sesión cuando el usuario puede ver la página; mientras tanto, null.
 * Sin sesión válida manda al login; sin permiso, a su página de inicio.
 */
export function useSesionRequerida(requisitos: Requisitos = {}): Sesion | null {
  const router = useRouter()
  const [sesion, setSesion] = useState<Sesion | null>(null)
  const { slug, soloSuperadmin } = requisitos
  const roles = requisitos.roles?.join(',')

  useEffect(() => {
    let vigente = true
    void auth.refrescar().then((actual) => {
      if (!vigente) return
      if (!actual) {
        router.replace('/login')
        return
      }
      if (!autorizado(actual, { slug, soloSuperadmin, roles: roles?.split(',') as Rol[] | undefined })) {
        router.replace(auth.destinoInicial(actual) ?? '/login')
        return
      }
      setSesion(actual)
    })
    return () => {
      vigente = false
    }
  }, [router, slug, soloSuperadmin, roles])

  return sesion
}
