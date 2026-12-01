'use client'

import { useRouter } from 'next/navigation'
import Link from 'next/link'

export default function RegistrationSuccess() {
  const router = useRouter()

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="max-w-md w-full bg-white rounded-lg shadow-md p-8 text-center">
        <div className="mb-6">
          <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-green-100">
            <svg className="h-8 w-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
        </div>
        
        <h1 className="text-2xl font-bold text-gray-900 mb-4">
          ¡Centro Registrado Exitosamente!
        </h1>
        
        <p className="text-gray-600 mb-6">
          Tu centro de transformación ha sido registrado correctamente. 
          Ahora puedes comenzar a gestionar tus programas y cursos.
        </p>
        
        <div className="space-y-3">
          <Link
            href="/login"
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition-colors inline-block"
          >
            Iniciar sesión
          </Link>
          
          <button
            onClick={() => router.back()}
            className="w-full bg-gray-100 text-gray-700 py-2 px-4 rounded-md hover:bg-gray-200 transition-colors"
          >
            Volver Atrás
          </button>
        </div>
      </div>
    </div>
  )
}
