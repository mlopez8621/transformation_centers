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
  valor: number
  status: string
  entrenador?: PeriodoEntrenador | null
  director?: number | null
  director_nombre?: string | null
}

export type EstadoPago = 'PENDIENTE' | 'ACUERDO' | 'COMPLETO'

export const ESTADOS_PAGO: Record<EstadoPago, string> = {
  PENDIENTE: 'Pendiente',
  ACUERDO: 'Acuerdo de pago',
  COMPLETO: 'Pago completo',
}

export type MedioPago = 'EFECTIVO' | 'TRANSFERENCIA' | 'DATAFONO' | 'OTRO'

export const MEDIOS_PAGO: Record<MedioPago, string> = {
  EFECTIVO: 'Efectivo',
  TRANSFERENCIA: 'Transferencia',
  DATAFONO: 'Datáfono',
  OTRO: 'Otro',
}

export interface Pago {
  id: number | string
  inscripcion: number | string
  fecha: string
  medio: MedioPago
  medio_nombre: string
  valor: number
  nota: string
  registrado_por: string | null
}

export interface Entrenador {
  id: number | string
  nombre: string
  telefono: string
  email: string
  notas: string
  activo: boolean
}

export interface PeriodoEntrenador {
  id: number | string
  entrenador: number | string
  entrenador_nombre: string
  entrenador_telefono: string
  desde: string
  hasta: string | null
  asignado_por: string | null
}

export interface InscripcionDePersona {
  id: number | string
  course: number | string
  course_name: string
  nivel: Nivel
  start_date: string
  status: string
  estado_pago: EstadoPago
  enrollment_date: string
}

export interface Persona {
  id: number | string
  nombre: string
  email: string
  celular: string
  documento: string
  notas: string
  angel_nombre: string
  angel_celular: string
  inscripciones: InscripcionDePersona[]
  camino: Camino
}

export type DatosPersona = Partial<Omit<Persona, 'id' | 'inscripciones' | 'camino'>>

export type Etapa = 'ESTUDIANTE' | 'PROSPECTO' | 'EGRESADO'

export const ETAPAS: Record<Etapa, string> = {
  ESTUDIANTE: 'Estudiante',
  PROSPECTO: 'Prospecto',
  EGRESADO: 'Egresado',
}

export type Motivo = 'SIN_INSCRIPCION' | 'NO_CONTINUO' | 'NO_SIGUIENTE' | 'SIN_PAGO'

export const MOTIVOS: Record<Motivo, string> = {
  SIN_INSCRIPCION: 'Registrada sin inscripción',
  NO_CONTINUO: 'No continuó el entrenamiento',
  NO_SIGUIENTE: 'No se inscribió en el siguiente',
  SIN_PAGO: 'Inscrita sin pago',
}

export interface ResumenInscripcion {
  id: number | string
  course: number | string
  course_name: string
  nivel: Nivel
  end_date: string
  status: string
}

export interface Camino {
  etapa: Etapa
  motivo: Motivo | null
  ultima: ResumenInscripcion | null
  actual: ResumenInscripcion | null
  siguiente_nivel: Nivel | null
  inscripcion_sin_pago: ResumenInscripcion | null
}

export interface Prospecto extends Camino {
  persona: number | string
  nombre: string
  email: string
  celular: string
  angel_nombre: string
  llamadas: number
  ultima_llamada: { fecha: string; resultado: ResultadoLlamada; resultado_nombre: string } | null
}

export type ResultadoLlamada = 'INTERESADO' | 'VOLVER_A_LLAMAR' | 'NO_CONTESTA' | 'NO_INTERESADO' | 'NUMERO_EQUIVOCADO'

export const RESULTADOS_LLAMADA: Record<ResultadoLlamada, string> = {
  INTERESADO: 'Interesado',
  VOLVER_A_LLAMAR: 'Volver a llamar',
  NO_CONTESTA: 'No contesta',
  NO_INTERESADO: 'No le interesa',
  NUMERO_EQUIVOCADO: 'Número equivocado',
}

export interface LlamadaInvitacion {
  id: number | string
  persona: number | string
  fecha: string
  resultado: ResultadoLlamada
  resultado_nombre: string
  edicion_invitada: number | string | null
  edicion_invitada_nombre: string | null
  nota: string
  registrado_por: string | null
}

export interface DiaEdicion {
  id: number | string
  course: number | string
  course_name: string
  numero: number
  fecha: string
  bloque: number
}

export interface FilaLlegada {
  inscripcion: number | string
  persona: number | string | null
  nombre: string
  celular: string
  estado_pago: EstadoPago
  puede_ingresar: boolean
  no_continuo: boolean
  llego_oficina: string | null
  oficina_por: string | null
  entro_sala: string | null
  sala_por: string | null
}

export interface Planilla {
  dia: Omit<DiaEdicion, 'course_name'> & { course_name: string }
  resumen: { esperados: number; en_oficina: number; en_sala: number; faltaron: number; sin_pago: number }
  personas: FilaLlegada[]
  faltaron: FilaLlegada[]
}

export type MomentoLlegada = 'oficina' | 'sala'

export type TipoAlerta = 'NO_VOLVIO' | 'NUNCA_LLEGO' | 'INTERMITENTE'

export const TIPOS_ALERTA: Record<TipoAlerta, string> = {
  NO_VOLVIO: 'No volvió',
  NUNCA_LLEGO: 'Nunca llegó',
  INTERMITENTE: 'Faltó y regresó',
}

interface DiaResumen {
  id: number | string
  numero: number
  fecha: string
  bloque: number
}

export interface AlertaDesercion {
  tipo: TipoAlerta
  inscripcion: number | string
  persona: number | string | null
  nombre: string
  celular: string
  angel_nombre: string
  angel_celular: string
  course: number | string
  course_name: string
  dias_totales: number
  dias_asistidos: number
  faltados: DiaResumen[]
  ultimo_asistido: DiaResumen | null
}

export interface EstudianteGrupo {
  inscripcion: number | string
  persona: number | string | null
  nombre: string
  celular: string
  angel_nombre: string
  angel_celular: string
  course: number | string
  course_name: string
  nivel: Nivel
  estado_pago: EstadoPago
  staff: number | null
  dias_cerrados: number
  dias_faltados: number
  notas: number
  faltas: number
}

export interface GrupoStaff {
  staff: number
  nombre: string
  email: string
  estudiantes: EstudianteGrupo[]
}

export interface GruposEdicion {
  course: number | string
  course_name: string
  nivel: Nivel
  rol: RolDelEquipo
  rol_nombre: string
  grupos: GrupoStaff[]
  sin_asignar: EstudianteGrupo[]
}

export type RolDelEquipo = 'REGISTRO' | 'DIRECTOR' | 'STAFF' | 'SENIOR'

export const ROLES_DEL_EQUIPO: [RolDelEquipo, string, string][] = [
  ['REGISTRO', 'Oficina', 'Personas, inscripciones, pagos y llegada'],
  ['DIRECTOR', 'Director', 'Oficina en todo el centro; gestiona los grupos y el seguimiento de las ediciones que dirige'],
  ['STAFF', 'Staff', 'Acompaña grupos del Básico y el Avanzado'],
  ['SENIOR', 'Senior', 'Acompaña grupos del Programa de Liderazgo'],
]

export interface Miembro {
  id: number
  first_name: string
  last_name: string
  email: string
  celular: string
  roles: RolDelEquipo[]
  es_admin: boolean
  puede_cambiar_clave: boolean
}

export type DatosMiembro = Partial<Pick<Miembro, 'first_name' | 'last_name' | 'email' | 'celular' | 'roles'>>

export type TipoNota = 'OBSERVACION' | 'FALTA'

export const TIPOS_NOTA: Record<TipoNota, string> = {
  OBSERVACION: 'Observación',
  FALTA: 'Falta',
}

export interface NotaObservador {
  id: number | string
  inscripcion: number | string
  course: number | string
  course_name: string
  tipo: TipoNota
  tipo_nombre: string
  texto: string
  autor: number | null
  autor_nombre: string | null
  created_at: string
}

export type EstadoLlamada = 'PROGRAMADA' | 'REALIZADA' | 'NO_REALIZADA'

export const ESTADOS_LLAMADA: Record<EstadoLlamada, string> = {
  PROGRAMADA: 'Programada',
  REALIZADA: 'Realizada',
  NO_REALIZADA: 'No realizada',
}

export interface LlamadaSeguimiento {
  id: number | string
  inscripcion: number | string
  estudiante_nombre: string
  celular: string
  course: number | string
  course_name: string
  staff: number | null
  staff_nombre: string | null
  fecha_hora: string
  estado: EstadoLlamada
  estado_nombre: string
  nota: string
  reprogramada_desde: number | string | null
  reprogramada_en: number | string | null
}

export interface ContactoStaff {
  nombre: string
  celular: string
}

export interface LlamadaDelEstudiante {
  id: number | string
  fecha_hora: string
  estado: EstadoLlamada
  estado_nombre: string
  course_name: string
  staff: ContactoStaff | null
}

export interface InicioEstudiante {
  nombre: string
  email: string
  centro: string
  persona: number | string | null
  inscripciones: {
    id: number | string
    course_name: string
    nivel: Nivel
    start_date: string
    end_date: string
    estado_pago: EstadoPago
    valor: number
    pagado: number
    saldo: number
    staff: ContactoStaff | null
    piezas: Record<CampoPieza, string> | null
  }[]
  proximas_llamadas: LlamadaDelEstudiante[]
  llamadas_recientes: LlamadaDelEstudiante[]
}

export interface AspectoRueda {
  id: number
  nombre: string
  orden: number
  activo: boolean
}

export interface Rueda {
  persona: number | string
  nombre: string
  aspectos: Pick<AspectoRueda, 'id' | 'nombre' | 'orden'>[]
  carta: { aspecto: number; texto: string; updated_at: string | null }[]
  evaluaciones: { id: number; fecha: string; puntajes: Record<string, number> }[]
  puntaje_maximo: number
}

export interface MensajeChat {
  id: number
  texto: string
  autor: number | null
  autor_nombre: string
  propio: boolean
  created_at: string
}

export interface Conversacion {
  id: number
  tipo: 'DIRECTA' | 'GRUPO'
  titulo: string
  course: number
  course_name: string
  participa: boolean
  sin_leer: number
  ultimo_mensaje: MensajeChat | null
}

export type CampoPieza = 'contrato_empoderante' | 'estiramiento' | 'cancion_cuna' | 'cancion_estiramiento'

export const PIEZAS_AVANZADO: [CampoPieza, string][] = [
  ['contrato_empoderante', 'Contrato empoderante'],
  ['estiramiento', 'Estiramiento'],
  ['cancion_cuna', 'Canción de cuna'],
  ['cancion_estiramiento', 'Canción del estiramiento'],
]

export interface PiezasAvanzado extends Record<CampoPieza, string> {
  id: number
  inscripcion: number | string
  actualizado_por_nombre: string | null
  updated_at: string
}

export interface Fundacion {
  id: number
  nombre: string
  descripcion: string
  contacto_nombre: string
  contacto_celular: string
  activa: boolean
  total_recaudado: number
}

export interface EquipoPL {
  id: number
  course: number
  course_name: string
  nombre: string
  integrantes_detalle: { id: number; nombre: string }[]
  total_recaudado: number
}

export interface Legado {
  id: number
  equipo: number
  equipo_nombre: string
  course: number
  course_name: string
  nombre: string
  fundacion: number
  fundacion_nombre: string
  descripcion: string
  total_recaudado: number
}

export interface RecaudoLegado {
  id: number
  legado: number
  fecha: string
  valor: number
  nota: string
  registrado_por_nombre: string | null
}

export interface Enrollment {
  id: number | string
  student?: number | string
  student_name: string
  student_email: string
  persona?: Pick<Persona, 'id' | 'celular' | 'angel_nombre' | 'angel_celular'> | null
  course: number | string
  tenant: string | number
  status: string
  enrollment_date?: string
  valor: number
  pagado: number
  saldo: number
  estado_pago: EstadoPago
  puede_ingresar: boolean
  staff?: number | null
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
  updateCourse: (centro: string, id: number | string, data: Partial<Course>) =>
    request<Course>(`/courses/${id}/`, enviar('PATCH', data), centro),
  deleteCourse: (centro: string, id: number | string) =>
    request<void>(`/courses/${id}/`, enviar('DELETE'), centro),
  getDias: (centro: string, curso: number | string) =>
    request<DiaEdicion[]>(`/courses/${curso}/dias/`, undefined, centro),
  generarDias: (centro: string, curso: number | string, fechas?: string[]) =>
    request<DiaEdicion[]>(`/courses/${curso}/dias/`, enviar('POST', fechas ? { fechas } : {}), centro),
  deleteDia: (centro: string, id: number | string) =>
    request<void>(`/dias/${id}/`, enviar('DELETE'), centro),
  getAlertasDesercion: (centro: string, filtros: { course?: string; tipo?: string } = {}) => {
    const query = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor) as [string, string][])
    const texto = query.toString()
    return getList<AlertaDesercion>(`/alertas-desercion/${texto ? `?${texto}` : ''}`, centro)
  },
  getPlanilla: (centro: string, dia: number | string) =>
    request<Planilla>(`/dias/${dia}/planilla/`, undefined, centro),
  marcarLlegada: (centro: string, dia: number | string, data: {
    inscripcion: number | string
    momento: MomentoLlegada
    presente: boolean
  }) => request<Planilla>(`/dias/${dia}/marcar/`, enviar('POST', data), centro),
  getGrupos: (centro: string, curso: number | string) =>
    request<GruposEdicion>(`/courses/${curso}/grupos/`, undefined, centro),
  asignarStaff: (centro: string, curso: number | string, inscripciones: (number | string)[], staff: number | null) =>
    request<GruposEdicion>(`/courses/${curso}/asignar-staff/`, enviar('POST', { inscripciones, staff }), centro),
  repartirStaff: (centro: string, curso: number | string, staff: number[]) =>
    request<GruposEdicion>(`/courses/${curso}/repartir-staff/`, enviar('POST', { staff }), centro),
  getMiGrupo: (centro: string, curso?: number | string) =>
    getList<EstudianteGrupo>(`/mi-grupo/${curso ? `?course=${curso}` : ''}`, centro),
  getNotas: (centro: string, filtro: { inscripcion?: number | string; persona?: number | string }) => {
    const query = new URLSearchParams()
    if (filtro.inscripcion) query.set('inscripcion', String(filtro.inscripcion))
    if (filtro.persona) query.set('persona', String(filtro.persona))
    return getList<NotaObservador>(`/notas/?${query.toString()}`, centro)
  },
  createNota: (centro: string, data: { inscripcion: number | string; tipo: TipoNota; texto: string }) =>
    request<NotaObservador>('/notas/', enviar('POST', data), centro),
  deleteNota: (centro: string, id: number | string) =>
    request<void>(`/notas/${id}/`, enviar('DELETE'), centro),
  getLlamadasSeguimiento: (centro: string, filtros: { desde?: string; hasta?: string; staff?: string; estado?: string }) => {
    const query = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor) as [string, string][])
    return getList<LlamadaSeguimiento>(`/llamadas-seguimiento/?${query.toString()}`, centro)
  },
  createLlamadaSeguimiento: (centro: string, data: { inscripcion: number | string; fecha_hora: string; nota?: string }) =>
    request<LlamadaSeguimiento>('/llamadas-seguimiento/', enviar('POST', data), centro),
  programarSeguimiento: (centro: string, data: {
    inscripcion: number | string
    hora: string
    dias_semana: number[]
    desde?: string
    hasta?: string
  }) => request<{ hasta: string; llamadas: LlamadaSeguimiento[] }>('/llamadas-seguimiento/programar/', enviar('POST', data), centro),
  updateLlamadaSeguimiento: (centro: string, id: number | string, data: { estado?: EstadoLlamada; nota?: string; fecha_hora?: string }) =>
    request<LlamadaSeguimiento>(`/llamadas-seguimiento/${id}/`, enviar('PATCH', data), centro),
  reprogramarLlamada: (centro: string, id: number | string, fecha_hora: string) =>
    request<LlamadaSeguimiento>(`/llamadas-seguimiento/${id}/reprogramar/`, enviar('POST', { fecha_hora }), centro),
  deleteLlamadaSeguimiento: (centro: string, id: number | string) =>
    request<void>(`/llamadas-seguimiento/${id}/`, enviar('DELETE'), centro),
  asignarEntrenador: (centro: string, curso: number | string, entrenador: number | string) =>
    request<PeriodoEntrenador>(`/courses/${curso}/entrenador/`, enviar('POST', { entrenador }), centro),
  quitarEntrenador: (centro: string, curso: number | string) =>
    request<void>(`/courses/${curso}/entrenador/`, enviar('DELETE'), centro),
  getHistorialEntrenadores: (centro: string, curso: number | string) =>
    request<PeriodoEntrenador[]>(`/courses/${curso}/entrenadores/`, undefined, centro),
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
    new_student_celular?: string
    angel_nombre?: string
    angel_celular?: string
    valor?: number
  }) => request<Enrollment>('/enrollments/', enviar('POST', data), centro),
  updateEnrollment: (centro: string, id: number | string, data: { valor?: number; status?: string }) =>
    request<Enrollment>(`/enrollments/${id}/`, enviar('PATCH', data), centro),
  getPagos: (centro: string, inscripcion: number | string) =>
    getList<Pago>(`/pagos/?inscripcion=${inscripcion}`, centro),
  createPago: (centro: string, data: {
    inscripcion: number | string
    valor: number
    medio: MedioPago
    fecha?: string
    nota?: string
  }) => request<Pago>('/pagos/', enviar('POST', data), centro),
  deletePago: (centro: string, id: number | string) =>
    request<void>(`/pagos/${id}/`, enviar('DELETE'), centro),
  getProspectos: (centro: string, filtros: { nivel?: string; sin_llamar?: boolean; q?: string } = {}) => {
    const query = new URLSearchParams()
    if (filtros.nivel) query.set('nivel', filtros.nivel)
    if (filtros.sin_llamar) query.set('sin_llamar', '1')
    if (filtros.q) query.set('q', filtros.q)
    const texto = query.toString()
    return getList<Prospecto>(`/prospectos/${texto ? `?${texto}` : ''}`, centro)
  },
  getLlamadasInvitacion: (centro: string, persona: number | string) =>
    getList<LlamadaInvitacion>(`/llamadas-invitacion/?persona=${persona}`, centro),
  createLlamadaInvitacion: (centro: string, data: {
    persona: number | string
    resultado: ResultadoLlamada
    edicion_invitada?: number | string | null
    fecha?: string
    nota?: string
  }) => request<LlamadaInvitacion>('/llamadas-invitacion/', enviar('POST', data), centro),
  deleteLlamadaInvitacion: (centro: string, id: number | string) =>
    request<void>(`/llamadas-invitacion/${id}/`, enviar('DELETE'), centro),
  getPersonas: (centro: string, texto = '') =>
    getList<Persona>(`/personas/${texto ? `?q=${encodeURIComponent(texto)}` : ''}`, centro),
  createPersona: (centro: string, data: DatosPersona) =>
    request<Persona>('/personas/', enviar('POST', data), centro),
  updatePersona: (centro: string, id: number | string, data: DatosPersona) =>
    request<Persona>(`/personas/${id}/`, enviar('PATCH', data), centro),
  darAcceso: (centro: string, persona: number | string) =>
    request<{ email: string; clave: string }>(`/personas/${persona}/acceso/`, enviar('POST', {}), centro),
  getInicioEstudiante: (centro: string) => request<InicioEstudiante>('/estudiante/', undefined, centro),
  cambiarClave: (actual: string, nueva: string) =>
    request<void>('/auth/cambiar-clave/', enviar('POST', { actual, nueva })),
  getAspectosRueda: (centro: string) => getList<AspectoRueda>('/aspectos-rueda/', centro),
  createAspectoRueda: (centro: string, data: Partial<AspectoRueda>) =>
    request<AspectoRueda>('/aspectos-rueda/', enviar('POST', data), centro),
  updateAspectoRueda: (centro: string, id: number, data: Partial<AspectoRueda>) =>
    request<AspectoRueda>(`/aspectos-rueda/${id}/`, enviar('PATCH', data), centro),
  deleteAspectoRueda: (centro: string, id: number) =>
    request<void>(`/aspectos-rueda/${id}/`, enviar('DELETE'), centro),
  getRueda: (centro: string, persona?: number | string) =>
    request<Rueda>(`/rueda/${persona ? `?persona=${persona}` : ''}`, undefined, centro),
  guardarCarta: (centro: string, declaraciones: { aspecto: number; texto: string }[], persona?: number | string) =>
    request<Rueda>('/rueda/carta/', enviar('POST', { declaraciones, ...(persona ? { persona } : {}) }), centro),
  puntuarRueda: (centro: string, puntajes: { aspecto: number; valor: number }[], persona?: number | string) =>
    request<Rueda>('/rueda/evaluaciones/', enviar('POST', { puntajes, ...(persona ? { persona } : {}) }), centro),
  getConversaciones: (centro: string, todas = false) =>
    getList<Conversacion>(`/conversaciones/${todas ? '?todas=1' : ''}`, centro),
  getMensajes: (centro: string, conversacion: number, despues = 0) =>
    request<MensajeChat[]>(`/conversaciones/${conversacion}/mensajes/${despues ? `?despues=${despues}` : ''}`, undefined, centro),
  enviarMensaje: (centro: string, conversacion: number, texto: string) =>
    request<MensajeChat>(`/conversaciones/${conversacion}/mensajes/`, enviar('POST', { texto }), centro),
  getPiezas: (centro: string, inscripcion: number | string) =>
    request<PiezasAvanzado[]>(`/piezas-avanzado/?inscripcion=${inscripcion}`, undefined, centro),
  guardarPiezas: (centro: string, inscripcion: number | string, piezas: Record<CampoPieza, string>) =>
    request<PiezasAvanzado>('/piezas-avanzado/', enviar('POST', { inscripcion, ...piezas }), centro),
  getFundaciones: (centro: string) => getList<Fundacion>('/fundaciones/', centro),
  createFundacion: (centro: string, data: Partial<Fundacion>) =>
    request<Fundacion>('/fundaciones/', enviar('POST', data), centro),
  updateFundacion: (centro: string, id: number, data: Partial<Fundacion>) =>
    request<Fundacion>(`/fundaciones/${id}/`, enviar('PATCH', data), centro),
  getEquiposPL: (centro: string, curso: number | string) =>
    getList<EquipoPL>(`/equipos-pl/?course=${curso}`, centro),
  createEquipoPL: (centro: string, data: { course: number | string; nombre: string; integrantes: (number | string)[] }) =>
    request<EquipoPL>('/equipos-pl/', enviar('POST', data), centro),
  updateEquipoPL: (centro: string, id: number, data: { nombre?: string; integrantes?: (number | string)[] }) =>
    request<EquipoPL>(`/equipos-pl/${id}/`, enviar('PATCH', data), centro),
  deleteEquipoPL: (centro: string, id: number) =>
    request<void>(`/equipos-pl/${id}/`, enviar('DELETE'), centro),
  getLegados: (centro: string, curso: number | string) =>
    getList<Legado>(`/legados/?course=${curso}`, centro),
  createLegado: (centro: string, data: { equipo: number; nombre: string; fundacion: number; descripcion?: string }) =>
    request<Legado>('/legados/', enviar('POST', data), centro),
  deleteLegado: (centro: string, id: number) =>
    request<void>(`/legados/${id}/`, enviar('DELETE'), centro),
  getRecaudos: (centro: string, legado: number) =>
    getList<RecaudoLegado>(`/recaudos-legado/?legado=${legado}`, centro),
  createRecaudo: (centro: string, data: { legado: number; valor: number; fecha?: string; nota?: string }) =>
    request<RecaudoLegado>('/recaudos-legado/', enviar('POST', data), centro),
  deleteRecaudo: (centro: string, id: number) =>
    request<void>(`/recaudos-legado/${id}/`, enviar('DELETE'), centro),
  deleteEnrollment: (centro: string, id: number | string) =>
    request<void>(`/enrollments/${id}/`, enviar('DELETE'), centro),
  getMiembros: (centro: string) => getList<Miembro>('/miembros/', centro),
  createMiembro: (centro: string, data: DatosMiembro) =>
    request<Miembro & { clave: string | null }>('/miembros/', enviar('POST', data), centro),
  updateMiembro: (centro: string, id: number, data: DatosMiembro) =>
    request<Miembro>(`/miembros/${id}/`, enviar('PATCH', data), centro),
  nuevaClaveMiembro: (centro: string, id: number) =>
    request<{ email: string; clave: string }>(`/miembros/${id}/clave/`, enviar('POST', {}), centro),
}
