'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { 
  BuildingOfficeIcon, 
  MapPinIcon, 
  PhoneIcon, 
  EnvelopeIcon,
  UserIcon,
  CalendarIcon
} from '@heroicons/react/24/outline'

interface Center {
  id: number
  name: string
  description: string
  address: string
  city: string
  postal_code: string
  phone: string
  email: string
  website?: string
  capacity: number
  is_active: boolean
  manager_name?: string
  created_at: string
}

export default function CentersPage() {
  const [centers, setCenters] = useState<Center[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Simulate API call
    setTimeout(() => {
      setCenters([
        {
          id: 1,
          name: 'Centro de Transformación Digital Madrid',
          description: 'Centro especializado en transformación digital y nuevas tecnologías.',
          address: 'Calle Gran Vía, 123',
          city: 'Madrid',
          postal_code: '28013',
          phone: '+34 91 123 4567',
          email: 'madrid@transformation.com',
          website: 'https://madrid.transformation.com',
          capacity: 200,
          is_active: true,
          manager_name: 'María García',
          created_at: '2024-01-15T10:00:00Z'
        },
        {
          id: 2,
          name: 'Centro de Innovación Barcelona',
          description: 'Centro de innovación y emprendimiento tecnológico.',
          address: 'Passeig de Gràcia, 456',
          city: 'Barcelona',
          postal_code: '08008',
          phone: '+34 93 234 5678',
          email: 'barcelona@transformation.com',
          website: 'https://barcelona.transformation.com',
          capacity: 150,
          is_active: true,
          manager_name: 'María García',
          created_at: '2024-01-20T10:00:00Z'
        },
        {
          id: 3,
          name: 'Centro Tecnológico Valencia',
          description: 'Centro de formación en tecnologías emergentes.',
          address: 'Avenida del Puerto, 789',
          city: 'Valencia',
          postal_code: '46023',
          phone: '+34 96 345 6789',
          email: 'valencia@transformation.com',
          website: 'https://valencia.transformation.com',
          capacity: 100,
          is_active: true,
          manager_name: 'María García',
          created_at: '2024-01-25T10:00:00Z'
        }
      ])
      setLoading(false)
    }, 1000)
  }, [])

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <Link href="/" className="text-primary-600 hover:text-primary-700 mr-4">
                ← Volver
              </Link>
              <h1 className="text-3xl font-bold text-gray-900">
                Centros de Transformación
              </h1>
            </div>
            <button className="btn btn-primary">
              + Nuevo Centro
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="card p-6">
            <div className="flex items-center">
              <BuildingOfficeIcon className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Centros</p>
                <p className="text-2xl font-semibold text-gray-900">{centers.length}</p>
              </div>
            </div>
          </div>
          
          <div className="card p-6">
            <div className="flex items-center">
              <UserIcon className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Capacidad Total</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {centers.reduce((sum, center) => sum + center.capacity, 0)}
                </p>
              </div>
            </div>
          </div>
          
          <div className="card p-6">
            <div className="flex items-center">
              <CalendarIcon className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Centros Activos</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {centers.filter(c => c.is_active).length}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Centers Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {centers.map((center) => (
            <div key={center.id} className="card p-6 hover:shadow-lg transition-shadow duration-200">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center">
                  <BuildingOfficeIcon className="h-8 w-8 text-primary-600" />
                  <h3 className="ml-3 text-lg font-semibold text-gray-900">
                    {center.name}
                  </h3>
                </div>
                <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                  center.is_active 
                    ? 'bg-green-100 text-green-800' 
                    : 'bg-red-100 text-red-800'
                }`}>
                  {center.is_active ? 'Activo' : 'Inactivo'}
                </span>
              </div>
              
              <p className="text-gray-600 mb-4">{center.description}</p>
              
              <div className="space-y-2 mb-4">
                <div className="flex items-center text-sm text-gray-500">
                  <MapPinIcon className="h-4 w-4 mr-2" />
                  {center.address}, {center.city} {center.postal_code}
                </div>
                <div className="flex items-center text-sm text-gray-500">
                  <PhoneIcon className="h-4 w-4 mr-2" />
                  {center.phone}
                </div>
                <div className="flex items-center text-sm text-gray-500">
                  <EnvelopeIcon className="h-4 w-4 mr-2" />
                  {center.email}
                </div>
                {center.manager_name && (
                  <div className="flex items-center text-sm text-gray-500">
                    <UserIcon className="h-4 w-4 mr-2" />
                    Gestor: {center.manager_name}
                  </div>
                )}
              </div>
              
              <div className="flex items-center justify-between">
                <div className="text-sm text-gray-500">
                  Capacidad: {center.capacity} estudiantes
                </div>
                <div className="flex space-x-2">
                  <button className="text-primary-600 hover:text-primary-700 text-sm font-medium">
                    Editar
                  </button>
                  <button className="text-gray-600 hover:text-gray-700 text-sm font-medium">
                    Ver Detalles
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}
