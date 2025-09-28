'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { 
  AcademicCapIcon, 
  ClockIcon, 
  ChartBarIcon,
  BookOpenIcon
} from '@heroicons/react/24/outline'

interface Program {
  id: number
  name: string
  description: string
  program_type: string
  duration_hours: number
  difficulty_level: number
  prerequisites: string
  is_active: boolean
  created_at: string
}

const programTypeLabels = {
  'technical': 'Técnico',
  'vocational': 'Vocacional',
  'certification': 'Certificación',
  'workshop': 'Taller',
  'course': 'Curso'
}

const difficultyLabels = {
  1: 'Básico',
  2: 'Intermedio',
  3: 'Avanzado',
  4: 'Experto',
  5: 'Profesional'
}

export default function ProgramsPage() {
  const [programs, setPrograms] = useState<Program[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    // Simulate API call
    setTimeout(() => {
      setPrograms([
        {
          id: 1,
          name: 'Desarrollo Web Full Stack',
          description: 'Programa completo de desarrollo web con tecnologías modernas.',
          program_type: 'technical',
          duration_hours: 400,
          difficulty_level: 3,
          prerequisites: 'Conocimientos básicos de programación',
          is_active: true,
          created_at: '2024-01-15T10:00:00Z'
        },
        {
          id: 2,
          name: 'Inteligencia Artificial y Machine Learning',
          description: 'Curso avanzado de IA y ML con Python y TensorFlow.',
          program_type: 'certification',
          duration_hours: 300,
          difficulty_level: 4,
          prerequisites: 'Conocimientos de Python y matemáticas',
          is_active: true,
          created_at: '2024-01-20T10:00:00Z'
        },
        {
          id: 3,
          name: 'Ciberseguridad',
          description: 'Programa especializado en seguridad informática.',
          program_type: 'technical',
          duration_hours: 250,
          difficulty_level: 3,
          prerequisites: 'Conocimientos de redes y sistemas',
          is_active: true,
          created_at: '2024-01-25T10:00:00Z'
        },
        {
          id: 4,
          name: 'Marketing Digital',
          description: 'Curso de marketing digital y redes sociales.',
          program_type: 'course',
          duration_hours: 120,
          difficulty_level: 2,
          prerequisites: 'Ninguno',
          is_active: true,
          created_at: '2024-02-01T10:00:00Z'
        },
        {
          id: 5,
          name: 'Taller de Blockchain',
          description: 'Taller intensivo de tecnología blockchain.',
          program_type: 'workshop',
          duration_hours: 40,
          difficulty_level: 3,
          prerequisites: 'Conocimientos básicos de programación',
          is_active: true,
          created_at: '2024-02-05T10:00:00Z'
        }
      ])
      setLoading(false)
    }, 1000)
  }, [])

  const filteredPrograms = programs.filter(program => {
    if (filter === 'all') return true
    return program.program_type === filter
  })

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
                Programas Educativos
              </h1>
            </div>
            <button className="btn btn-primary">
              + Nuevo Programa
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="card p-6">
            <div className="flex items-center">
              <AcademicCapIcon className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Programas</p>
                <p className="text-2xl font-semibold text-gray-900">{programs.length}</p>
              </div>
            </div>
          </div>
          
          <div className="card p-6">
            <div className="flex items-center">
              <ClockIcon className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Horas Totales</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {programs.reduce((sum, program) => sum + program.duration_hours, 0)}
                </p>
              </div>
            </div>
          </div>
          
          <div className="card p-6">
            <div className="flex items-center">
              <ChartBarIcon className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Programas Activos</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {programs.filter(p => p.is_active).length}
                </p>
              </div>
            </div>
          </div>
          
          <div className="card p-6">
            <div className="flex items-center">
              <BookOpenIcon className="h-8 w-8 text-orange-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Tipos Diferentes</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {new Set(programs.map(p => p.program_type)).size}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="mb-6">
          <div className="flex space-x-4">
            <button
              onClick={() => setFilter('all')}
              className={`px-4 py-2 rounded-lg font-medium ${
                filter === 'all'
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Todos
            </button>
            {Object.entries(programTypeLabels).map(([key, label]) => (
              <button
                key={key}
                onClick={() => setFilter(key)}
                className={`px-4 py-2 rounded-lg font-medium ${
                  filter === key
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Programs Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredPrograms.map((program) => (
            <div key={program.id} className="card p-6 hover:shadow-lg transition-shadow duration-200">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center">
                  <AcademicCapIcon className="h-8 w-8 text-primary-600" />
                  <h3 className="ml-3 text-lg font-semibold text-gray-900">
                    {program.name}
                  </h3>
                </div>
                <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                  program.is_active 
                    ? 'bg-green-100 text-green-800' 
                    : 'bg-red-100 text-red-800'
                }`}>
                  {program.is_active ? 'Activo' : 'Inactivo'}
                </span>
              </div>
              
              <p className="text-gray-600 mb-4">{program.description}</p>
              
              <div className="space-y-2 mb-4">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-500">Tipo:</span>
                  <span className="font-medium">
                    {programTypeLabels[program.program_type as keyof typeof programTypeLabels]}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-500">Duración:</span>
                  <span className="font-medium">{program.duration_hours} horas</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-500">Dificultad:</span>
                  <span className="font-medium">
                    {difficultyLabels[program.difficulty_level as keyof typeof difficultyLabels]}
                  </span>
                </div>
                <div className="text-sm">
                  <span className="text-gray-500">Prerrequisitos:</span>
                  <p className="text-gray-700 mt-1">{program.prerequisites}</p>
                </div>
              </div>
              
              <div className="flex items-center justify-between">
                <div className="flex space-x-2">
                  <button className="text-primary-600 hover:text-primary-700 text-sm font-medium">
                    Editar
                  </button>
                  <button className="text-gray-600 hover:text-gray-700 text-sm font-medium">
                    Ver Cursos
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
