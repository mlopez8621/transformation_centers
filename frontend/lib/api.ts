import { auth } from './auth'

const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')

export interface Tenant {
  id: string
  name: string
  slug: string
  description: string
  email: string
  phone: string
  address: string
  city: string
  logo?: string | null
  is_active: boolean
}

export type Nivel = 'BASICO' | 'AVANZADO' | 'PL'

export const NIVELES: Record<Nivel, string> = {
  BASICO: 'Básico',
  AVANZADO: 'Avanzado',
  PL: 'Programa de Liderazgo',
}

export interface Program {
  id: number | string
  name: string
  nivel: Nivel
  description: string
  program_type: string
  duration_hours: number
  difficulty_level: number
  prerequisites: string
  is_active: boolean
  tenant: string | number
}

export interface Course {
  id: number | string
  name: string
  program: number | string
  nivel?: Nivel
  tenant: string | number
  start_date: string
  end_date: string
  max_students: number
  current_students: number
  status: string
  director?: PeriodoDirector | null
}

export interface Entrenador {
  id: number | string
  nombre: string
  telefono: string
  email: string
  notas: string
  activo: boolean
}

export interface PeriodoDirector {
  id: number | string
  entrenador: number | string
  entrenador_nombre: string
  entrenador_telefono: string
  desde: string
  hasta: string | null
  asignado_por: string | null
}

export interface Enrollment {
  id: number | string
  student?: number | string
  student_name: string
  student_email: string
  course: number | string
  tenant: string | number
  status: string
  enrollment_date?: string
}

/**
 * `centro` es el slug del centro al que pertenecen los datos; viaja en el
 * encabezado X-Centro. Sin centro, solo el superadmin puede consultar.
 */
async function request<T>(path: string, options?: RequestInit, centro?: string): Promise<T> {
  const token = auth.getToken()
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Token ${token}` } : {}),
      ...(centro ? { 'X-Centro': centro } : {}),
      ...(options?.headers || {}),
    },
  })
  if (response.status === 401 && token) {
    auth.limpiar()
    window.location.href = '/login?expirada=1'
    throw new Error('Tu sesión expiró. Inicia sesión de nuevo.')
  }
  if (!response.ok) {
    let message = 'No se pudo completar la acción'
    try {
      const body = await response.json()
      if (typeof body === 'string') message = body
      else if (body.error) message = String(body.error)
      else if (body.detail) message = String(body.detail)
      else if (body && typeof body === 'object') {
        message = Object.entries(body)
          .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(' ') : value}`)
          .join(' ')
      }
    } catch {
      // La respuesta no trae JSON.
    }
    throw new Error(message)
  }
  if (response.status === 204) return undefined as T
  return response.json()
}

async function getList<T>(path: string, centro?: string): Promise<T[]> {
  const data = await request<T[] | { results?: T[] }>(path, undefined, centro)
  return Array.isArray(data) ? data : data.results ?? []
}

const enviar = (method: string, data?: unknown): RequestInit => ({
  method,
  ...(data === undefined ? {} : { body: JSON.stringify(data) }),
})

export const api = {
  getTenants: () => getList<Tenant>('/tenants/'),
  updateTenant: (id: string, data: Partial<Tenant>) =>
    request<Tenant>(`/tenants/${id}/`, enviar('PATCH', data)),
  getPrograms: (centro?: string) => getList<Program>('/programs/', centro),
  createProgram: (centro: string, data: Partial<Program>) =>
    request<Program>('/programs/', enviar('POST', data), centro),
  updateProgram: (centro: string, id: number | string, data: Partial<Program>) =>
    request<Program>(`/programs/${id}/`, enviar('PATCH', data), centro),
  deleteProgram: (centro: string, id: number | string) =>
    request<void>(`/programs/${id}/`, enviar('DELETE'), centro),
  getCourses: (centro?: string) => getList<Course>('/courses/', centro),
  createCourse: (centro: string, data: Partial<Course>) =>
    request<Course>('/courses/', enviar('POST', data), centro),
  deleteCourse: (centro: string, id: number | string) =>
    request<void>(`/courses/${id}/`, enviar('DELETE'), centro),
  asignarDirector: (centro: string, curso: number | string, entrenador: number | string) =>
    request<PeriodoDirector>(`/courses/${curso}/director/`, enviar('POST', { entrenador }), centro),
  quitarDirector: (centro: string, curso: number | string) =>
    request<void>(`/courses/${curso}/director/`, enviar('DELETE'), centro),
  getHistorialDirectores: (centro: string, curso: number | string) =>
    request<PeriodoDirector[]>(`/courses/${curso}/directores/`, undefined, centro),
  getEntrenadores: (centro: string, soloActivos = false) =>
    getList<Entrenador>(`/entrenadores/${soloActivos ? '?activos=1' : ''}`, centro),
  createEntrenador: (centro: string, data: Partial<Entrenador>) =>
    request<Entrenador>('/entrenadores/', enviar('POST', data), centro),
  updateEntrenador: (centro: string, id: number | string, data: Partial<Entrenador>) =>
    request<Entrenador>(`/entrenadores/${id}/`, enviar('PATCH', data), centro),
  deleteEntrenador: (centro: string, id: number | string) =>
    request<void>(`/entrenadores/${id}/`, enviar('DELETE'), centro),
  getEnrollments: (centro?: string) => getList<Enrollment>('/enrollments/', centro),
  createEnrollment: (centro: string, data: {
    course: number | string
    new_student_name: string
    new_student_email: string
  }) => request<Enrollment>('/enrollments/', enviar('POST', data), centro),
  deleteEnrollment: (centro: string, id: number | string) =>
    request<void>(`/enrollments/${id}/`, enviar('DELETE'), centro),
}
