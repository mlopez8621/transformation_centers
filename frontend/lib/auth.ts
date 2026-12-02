const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')
const SESSION_KEY = 'tc_sesion'

export type Rol = 'ADMIN_CENTRO' | 'REGISTRO' | 'DIRECTOR' | 'STAFF' | 'SENIOR' | 'ESTUDIANTE'

/** Acompañan a un grupo: el staff en el Básico y el Avanzado, el senior en el Programa de Liderazgo. */
export const ROLES_ACOMPANANTE: Rol[] = ['STAFF', 'SENIOR']

/** Trabajo de oficina: personas, inscripciones, pagos y llegada. El director también lo hace. */
export const ROLES_OFICINA: Rol[] = ['REGISTRO', 'DIRECTOR']

export const ROLES_PANEL_CENTRO: Rol[] = ['ADMIN_CENTRO', ...ROLES_OFICINA]

export const ROLES_LLEGADA: Rol[] = [...ROLES_PANEL_CENTRO, ...ROLES_ACOMPANANTE]

export const ROLES_GRUPO: Rol[] = ['ADMIN_CENTRO', ...ROLES_ACOMPANANTE]

/** Notas, llamadas y mensajes: quienes acompañan un grupo y el director de la edición. */
export const ROLES_SEGUIMIENTO: Rol[] = [...ROLES_GRUPO, 'DIRECTOR']

export interface Membresia {
  centro_id: string
  centro_slug: string
  centro_nombre: string
  rol: Rol
}

export interface Sesion {
  token: string
  usuario: {
    id: number
    email: string
    nombre: string
    es_superadmin: boolean
  }
  membresias: Membresia[]
  inactividad_segundos: number
}

function leer(): Sesion | null {
  if (typeof window === 'undefined') return null
  try {
    const guardada = localStorage.getItem(SESSION_KEY)
    return guardada ? (JSON.parse(guardada) as Sesion) : null
  } catch {
    return null
  }
}

function guardar(sesion: Sesion) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(sesion))
}

async function mensajeDeError(response: Response, porDefecto: string) {
  try {
    const body = await response.json()
    return String(body.error || body.detail || porDefecto)
  } catch {
    return porDefecto
  }
}

export const auth = {
  async login(email: string, password: string): Promise<Sesion> {
    const response = await fetch(`${API_URL}/auth/login/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    })
    if (!response.ok) {
      throw new Error(await mensajeDeError(response, 'No se pudo iniciar sesión'))
    }
    const sesion = (await response.json()) as Sesion
    guardar(sesion)
    return sesion
  },

  getSesion: leer,

  getToken() {
    return leer()?.token ?? null
  },

  limpiar() {
    if (typeof window !== 'undefined') localStorage.removeItem(SESSION_KEY)
  },

  /** Borra la sesión local de inmediato y avisa al servidor en segundo plano. */
  logout() {
    const token = this.getToken()
    this.limpiar()
    if (!token) return
    fetch(`${API_URL}/auth/logout/`, {
      method: 'POST',
      headers: { Authorization: `Token ${token}` },
      keepalive: true,
    }).catch(() => {
      // Si el servidor no responde, el token vence solo por inactividad.
    })
  },

  /** Valida el token contra el servidor y actualiza los datos guardados. */
  async refrescar(): Promise<Sesion | null> {
    const actual = leer()
    if (!actual) return null
    try {
      const response = await fetch(`${API_URL}/auth/me/`, {
        headers: { Authorization: `Token ${actual.token}` },
      })
      if (!response.ok) {
        this.limpiar()
        return null
      }
      const datos = await response.json()
      const sesion: Sesion = { ...datos, token: actual.token }
      guardar(sesion)
      return sesion
    } catch {
      return null
    }
  },

  centrosGestionables(sesion: Sesion): Membresia[] {
    const vistos = new Set<string>()
    return sesion.membresias.filter((m) => {
      if (!ROLES_PANEL_CENTRO.includes(m.rol) || vistos.has(m.centro_slug)) return false
      vistos.add(m.centro_slug)
      return true
    })
  },

  tieneRol(sesion: Sesion, slug: string, roles: Rol[]) {
    return sesion.membresias.some((m) => m.centro_slug === slug && roles.includes(m.rol))
  },

  /** Página a la que va el usuario al entrar, o null si su perfil aún no tiene vista. */
  destinoInicial(sesion: Sesion): string | null {
    if (sesion.usuario.es_superadmin) return '/admin/dashboard'
    const centros = this.centrosGestionables(sesion)
    if (centros.length > 0) return `/center/${centros[0].centro_slug}/dashboard`
    const staff = sesion.membresias.find((m) => ROLES_ACOMPANANTE.includes(m.rol))
    if (staff) return `/center/${staff.centro_slug}/mi-grupo`
    const estudiante = sesion.membresias.find((m) => m.rol === 'ESTUDIANTE')
    return estudiante ? `/estudiante/${estudiante.centro_slug}` : null
  },
}
