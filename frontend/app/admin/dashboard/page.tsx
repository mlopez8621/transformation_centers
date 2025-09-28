'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { api, Tenant, Program, Course, Enrollment } from '@/lib/api'
import { auth } from '@/lib/auth'

export default function AdminDashboard() {
  const router = useRouter()
  const [centers, setCenters] = useState<Tenant[]>([])
  const [programs, setPrograms] = useState<Program[]>([])
  const [courses, setCourses] = useState<Course[]>([])
  const [enrollments, setEnrollments] = useState<Enrollment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedCenter, setSelectedCenter] = useState<Tenant | null>(null)
  const [authChecked, setAuthChecked] = useState(false)

  useEffect(() => {
    // Check authentication first
    if (!auth.isAuthenticated() || !auth.isAdmin()) {
      router.push('/admin/login')
      return
    }
    setAuthChecked(true)

    const fetchData = async () => {
      try {
        setLoading(true)
        const [tenants, programsData, coursesData, enrollmentsData] = await Promise.all([
          api.getTenants(),
          api.getPrograms(),
          api.getCourses(),
          api.getEnrollments(),
        ])
        
        setCenters(tenants)
        setPrograms(programsData)
        setCourses(coursesData)
        setEnrollments(enrollmentsData)
        
      } catch (err) {
        setError('Error al cargar los datos')
        console.error('Error fetching data:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [router])

  if (!authChecked) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-red-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Verificando acceso...</p>
        </div>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-red-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Cargando dashboard...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-600 text-6xl mb-4">⚠️</div>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Error</h1>
          <p className="text-gray-600">{error}</p>
        </div>
      </div>
    )
  }

  const totalRevenue = enrollments.reduce((sum, enrollment) => {
    const course = courses.find(c => c.id === enrollment.course)
    return sum + (course ? course.price : 0)
  }, 0)

  const activeCenters = centers.filter(c => c.is_active).length
  const totalStudents = enrollments.length

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header del Administrador */}
      <header className="bg-white shadow-sm border-l-4 border-red-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex justify-between items-center">
            <div className="flex items-center space-x-4">
              <div className="h-12 w-12 bg-red-100 rounded-full flex items-center justify-center">
                <svg className="h-6 w-6 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                </svg>
              </div>
              <div>
                <h1 className="text-3xl font-bold text-gray-900">Panel de Administración</h1>
                <p className="text-gray-600">Gestión de todos los centros de transformación</p>
              </div>
            </div>
            <div className="flex space-x-4">
              <button 
                onClick={() => window.open('http://localhost:8000/admin/', '_blank')}
                className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
              >
                Django Admin
              </button>
              <button 
                onClick={() => {
                  auth.logout()
                  window.location.href = '/'
                }}
                className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-200 transition-colors"
              >
                Cerrar Sesión
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Estadísticas Generales */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-blue-500">
            <div className="flex items-center">
              <div className="p-2 bg-blue-100 rounded-lg">
                <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Centros</p>
                <p className="text-2xl font-semibold text-gray-900">{centers.length}</p>
                <p className="text-xs text-gray-400">Registrados en la plataforma</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-green-500">
            <div className="flex items-center">
              <div className="p-2 bg-green-100 rounded-lg">
                <svg className="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Centros Activos</p>
                <p className="text-2xl font-semibold text-gray-900">{activeCenters}</p>
                <p className="text-xs text-gray-400">Operando actualmente</p>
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
                <p className="text-sm font-medium text-gray-500">Total Estudiantes</p>
                <p className="text-2xl font-semibold text-gray-900">{totalStudents}</p>
                <p className="text-xs text-gray-400">Inscritos en todos los centros</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-orange-500">
            <div className="flex items-center">
              <div className="p-2 bg-orange-100 rounded-lg">
                <svg className="w-6 h-6 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Ingresos Totales</p>
                <p className="text-2xl font-semibold text-gray-900">€{totalRevenue.toFixed(2)}</p>
                <p className="text-xs text-gray-400">Generados por todos los centros</p>
              </div>
            </div>
          </div>
        </div>

        {/* Lista de Centros */}
        <div className="bg-white rounded-lg shadow">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-semibold text-gray-900">Centros Registrados</h3>
          </div>
          <div className="divide-y divide-gray-200">
            {centers.map((center) => (
              <div key={center.id} className="px-6 py-4 hover:bg-gray-50">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    {center.logo && (
                      <img
                        src={center.logo}
                        alt={`${center.name} logo`}
                        className="w-10 h-10 rounded-full object-cover"
                      />
                    )}
                    <div>
                      <h4 className="text-lg font-medium text-gray-900">{center.name}</h4>
                      <p className="text-gray-600">{center.email} • {center.city}</p>
                      <p className="text-sm text-gray-500">{center.description}</p>
                    </div>
                  </div>
                  <div className="flex items-center space-x-4">
                    <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                      center.is_active 
                        ? 'bg-green-100 text-green-800' 
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {center.is_active ? 'Activo' : 'Inactivo'}
                    </span>
                    <div className="flex space-x-2">
                      <button 
                        onClick={() => window.open(`/center/${center.slug}/dashboard`, '_blank')}
                        className="bg-blue-600 text-white px-3 py-1 rounded-md hover:bg-blue-700 transition-colors text-sm"
                      >
                        Ver Dashboard
                      </button>
                      <button 
                        onClick={() => window.open(`http://localhost:8000/admin/tenants/tenant/${center.id}/change/`, '_blank')}
                        className="bg-gray-600 text-white px-3 py-1 rounded-md hover:bg-gray-700 transition-colors text-sm"
                      >
                        Editar
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Acceso Rápido */}
        <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Django Admin</h3>
            <p className="text-gray-600 mb-4">Acceso completo a la administración de Django</p>
            <button 
              onClick={() => window.open('http://localhost:8000/admin/', '_blank')}
              className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition-colors"
            >
              Abrir Django Admin
            </button>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Registrar Centro</h3>
            <p className="text-gray-600 mb-4">Crear un nuevo centro de transformación</p>
            <button 
              onClick={() => window.location.href = '/register'}
              className="w-full bg-green-600 text-white py-2 px-4 rounded-md hover:bg-green-700 transition-colors"
            >
              Nuevo Centro
            </button>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Reportes</h3>
            <p className="text-gray-600 mb-4">Generar reportes y estadísticas</p>
            <button className="w-full bg-purple-600 text-white py-2 px-4 rounded-md hover:bg-purple-700 transition-colors">
              Ver Reportes
            </button>
          </div>
        </div>
      </main>
    </div>
  )
}
