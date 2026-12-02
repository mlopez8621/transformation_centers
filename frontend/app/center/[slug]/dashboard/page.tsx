'use client'

import { useState, useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import CambiarClave from '@/components/CambiarClave'
import { api, Tenant, Program, Course, Enrollment } from '@/lib/api'
import { auth } from '@/lib/auth'
import { pesos } from '@/lib/formato'
import { useSesionRequerida } from '@/lib/useSesion'

export default function CenterDashboard() {
  const params = useParams()
  const router = useRouter()
  const slug = params.slug as string
  const sesion = useSesionRequerida({ slug })
  const puedeConfigurar = Boolean(
    sesion && (sesion.usuario.es_superadmin || auth.tieneRol(sesion, slug, ['ADMIN_CENTRO']))
  )
  const esDirector = Boolean(sesion && auth.tieneRol(sesion, slug, ['DIRECTOR']))
  
  const [center, setCenter] = useState<Tenant | null>(null)
  const [programs, setPrograms] = useState<Program[]>([])
  const [courses, setCourses] = useState<Course[]>([])
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchCenterData = async () => {
      try {
        setLoading(true)
        
        // Obtener datos del centro
        const [tenants, programsData, coursesData, enrollmentsData] = await Promise.all([
          api.getTenants(),
          api.getPrograms(slug),
          api.getCourses(slug),
          api.getEnrollments(slug),
        ])
        
        // Encontrar el centro por slug
        const centerData = tenants.find(t => t.slug === slug)
        if (!centerData) {
          throw new Error('Centro no encontrado')
        }
        
        setCenter(centerData)
        setPrograms(programsData)
        setCourses(coursesData)
        setEnrollments(enrollmentsData)
        
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Error al cargar los datos')
        console.error('Error fetching center data:', err)
      } finally {
        setLoading(false)
      }
    }

    if (slug && sesion) {
      fetchCenterData()
    }
  }, [slug, sesion])

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Cargando dashboard...</p>
        </div>
      </div>
    )
  }

  if (error || !center) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-600 text-6xl mb-4">⚠️</div>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Error</h1>
          <p className="text-gray-600">{error || 'Centro no encontrado'}</p>
          <button 
            onClick={() => window.location.href = '/'}
            className="mt-4 bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
          >
            Volver al Inicio
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header del Centro */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex justify-between items-center">
            <div className="flex items-center space-x-4">
              {center.logo && (
                <img
                  src={center.logo}
                  alt={`${center.name} logo`}
                  className="w-12 h-12 rounded-full object-cover"
                />
              )}
              <div>
                <h1 className="text-3xl font-bold text-gray-900">{center.name}</h1>
                <p className="text-gray-600">{center.description}</p>
              </div>
            </div>
            <div className="flex space-x-4">
              {puedeConfigurar && (
                <button
                  type="button"
                  onClick={() => router.push(`/center/${slug}/settings`)}
                  className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
                >
                  Configuración
                </button>
              )}
              <button
                type="button"
                onClick={() => {
                  auth.logout()
                  router.replace('/login')
                }}
                className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200 transition-colors"
              >
                Salir
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Estadísticas del Centro */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-blue-500">
            <div className="flex items-center">
              <div className="p-2 bg-blue-100 rounded-lg">
                <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C19.832 18.477 18.246 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Mis Programas</p>
                <p className="text-2xl font-semibold text-gray-900">{programs.length}</p>
                <p className="text-xs text-gray-400">Programas activos</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-green-500">
            <div className="flex items-center">
              <div className="p-2 bg-green-100 rounded-lg">
                <svg className="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Mis Cursos</p>
                <p className="text-2xl font-semibold text-gray-900">{courses.length}</p>
                <p className="text-xs text-gray-400">Cursos disponibles</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-purple-500">
            <div className="flex items-center">
              <div className="p-2 bg-purple-100 rounded-lg">
                <svg className="w-6 h-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Mis Estudiantes</p>
                <p className="text-2xl font-semibold text-gray-900">{enrollments.length}</p>
                <p className="text-xs text-gray-400">Estudiantes inscritos</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-orange-500">
            <div className="flex items-center">
              <div className="p-2 bg-orange-100 rounded-lg">
                <svg className="w-6 h-6 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Mis Ingresos</p>
                <p className="text-2xl font-semibold text-gray-900">{pesos(0)}</p>
                <p className="text-xs text-gray-400">Generados por mi centro</p>
              </div>
            </div>
          </div>
        </div>

        {/* Acciones Rápidas */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Gestionar Programas</h3>
            <p className="text-gray-600 mb-4">Crea y administra tus programas de transformación</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/programs`)}
              className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition-colors"
            >
              Ver Programas
            </button>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Gestionar Cursos</h3>
            <p className="text-gray-600 mb-4">Organiza tus cursos y horarios</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/courses`)}
              className="w-full bg-green-600 text-white py-2 px-4 rounded-md hover:bg-green-700 transition-colors"
            >
              Ver Cursos
            </button>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Estudiantes</h3>
            <p className="text-gray-600 mb-4">Gestiona inscripciones y seguimiento</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/students`)}
              className="w-full bg-purple-600 text-white py-2 px-4 rounded-md hover:bg-purple-700 transition-colors"
            >
              Ver Estudiantes
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Personas</h3>
            <p className="text-gray-600 mb-4">Ficha de cada persona, su ángel y su recorrido</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/personas`)}
              className="w-full bg-teal-600 text-white py-2 px-4 rounded-md hover:bg-teal-700 transition-colors"
            >
              Ver Personas
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Prospectos</h3>
            <p className="text-gray-600 mb-4">Quienes no siguieron: llamarlos e invitarlos al próximo taller</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/prospectos`)}
              className="w-full bg-amber-600 text-white py-2 px-4 rounded-md hover:bg-amber-700 transition-colors"
            >
              Ver Prospectos
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Llegada del día</h3>
            <p className="text-gray-600 mb-4">Oficina y sala de cada día; quién faltó</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/llegada`)}
              className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
            >
              Abrir Llegada
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Alertas de deserción</h3>
            <p className="text-gray-600 mb-4">Quién no volvió o viene faltando</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/alertas`)}
              className="w-full bg-red-600 text-white py-2 px-4 rounded-md hover:bg-red-700 transition-colors"
            >
              Ver Alertas
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Grupos</h3>
            <p className="text-gray-600 mb-4">A quién acompaña cada staff o senior en la edición</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/grupos`)}
              className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
            >
              Ver Grupos
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Llamadas de seguimiento</h3>
            <p className="text-gray-600 mb-4">Calendario de llamadas entre un entrenamiento y el siguiente</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/llamadas`)}
              className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
            >
              Ver Calendario
            </button>
          </div>

          {puedeConfigurar && (
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Equipo del centro</h3>
              <p className="text-gray-600 mb-4">Oficina, directores, staff (Básico y Avanzado) y senior (Programa de Liderazgo)</p>
              <button
                type="button"
                onClick={() => router.push(`/center/${slug}/equipo`)}
                className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
              >
                Ver Equipo
              </button>
            </div>
          )}

          {(puedeConfigurar || esDirector) && (
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Mensajes</h3>
              <p className="text-gray-600 mb-4">{puedeConfigurar ? 'Conversaciones del staff con sus grupos' : 'Conversaciones de los grupos de las ediciones que diriges'}</p>
              <button
                type="button"
                onClick={() => router.push(`/center/${slug}/mensajes`)}
                className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
              >
                Ver Mensajes
              </button>
            </div>
          )}

          {puedeConfigurar && (
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Rueda de la vida</h3>
              <p className="text-gray-600 mb-4">Aspectos de la cometa y de la carta de logros</p>
              <button
                type="button"
                onClick={() => router.push(`/center/${slug}/aspectos`)}
                className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
              >
                Ajustar Aspectos
              </button>
            </div>
          )}

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Equipos y legados</h3>
            <p className="text-gray-600 mb-4">Programa de Liderazgo: legados, fundaciones y recaudos</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/legados`)}
              className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors"
            >
              Ver Legados
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Entrenadores</h3>
            <p className="text-gray-600 mb-4">Directorio de los entrenadores que llevan las ediciones</p>
            <button
              type="button"
              onClick={() => router.push(`/center/${slug}/entrenadores`)}
              className="w-full bg-orange-600 text-white py-2 px-4 rounded-md hover:bg-orange-700 transition-colors"
            >
              Ver Entrenadores
            </button>
          </div>
        </div>

        {/* Información del Centro */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Información del Centro</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h4 className="font-medium text-gray-900">Contacto</h4>
              <p className="text-gray-600">📧 {center.email}</p>
              <p className="text-gray-600">📞 {center.phone}</p>
              <p className="text-gray-600">📍 {center.address}, {center.city}</p>
            </div>
            <div>
              <h4 className="font-medium text-gray-900">Estado</h4>
              <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                center.is_active 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-red-100 text-red-800'
              }`}>
                {center.is_active ? 'Activo' : 'Inactivo'}
              </span>
            </div>
          </div>
        </div>

        <section className="mt-8 bg-white rounded-lg shadow p-6 max-w-md">
          <CambiarClave />
        </section>
      </main>
    </div>
  )
}
