'use client'

import { FormEvent, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { auth, Membresia, Sesion } from '@/lib/auth'

const SIN_VISTA = 'Tu perfil todavía no tiene una vista disponible. Pide acceso al administrador de tu centro.'

export default function Login() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const [centros, setCentros] = useState<Membresia[]>([])

  const entrar = (sesion: Sesion) => {
    const gestionables = auth.centrosGestionables(sesion)
    if (!sesion.usuario.es_superadmin && gestionables.length > 1) {
      setCentros(gestionables)
      return
    }
    const destino = auth.destinoInicial(sesion)
    if (destino) {
      router.replace(destino)
    } else {
      setError(SIN_VISTA)
    }
  }

  useEffect(() => {
    if (new URLSearchParams(window.location.search).get('expirada')) {
      setAviso('Tu sesión se cerró por inactividad. Inicia sesión de nuevo.')
    }
    void auth.refrescar().then((sesion) => {
      if (sesion && auth.destinoInicial(sesion)) entrar(sesion)
    })
  }, [])

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setAviso(null)
    try {
      entrar(await auth.login(email, password))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar sesión')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="max-w-md w-full bg-white rounded-lg shadow-md p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Iniciar sesión</h1>
          <p className="text-gray-600">Accede a tu centro de transformación</p>
        </div>

        {aviso && (
          <div className="mb-6 bg-yellow-50 border border-yellow-200 rounded-md p-4 text-sm text-yellow-800">
            {aviso}
          </div>
        )}

        {error && (
          <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {centros.length > 0 ? (
          <div className="space-y-3">
            <p className="text-gray-700 font-medium">¿A qué centro quieres entrar?</p>
            {centros.map((centro) => (
              <button
                key={centro.centro_slug}
                type="button"
                onClick={() => router.replace(`/center/${centro.centro_slug}/dashboard`)}
                className="w-full text-left border border-gray-200 rounded-md px-4 py-3 hover:bg-blue-50 hover:border-blue-300"
              >
                {centro.centro_nombre}
              </button>
            ))}
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-gray-700">
                Correo electrónico
              </label>
              <input
                type="email"
                id="email"
                name="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                placeholder="tu@correo.com"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-gray-700">
                Contraseña
              </label>
              <input
                type="password"
                id="password"
                name="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                placeholder="••••••••"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
            >
              {loading ? 'Iniciando sesión...' : 'Iniciar sesión'}
            </button>

            <p className="text-sm text-center text-gray-600">
              ¿No tienes centro?{' '}
              <a href="/register" className="font-medium text-blue-600 hover:text-blue-500">
                Regístralo
              </a>
            </p>
          </form>
        )}

        <div className="mt-6 text-center">
          <button type="button" onClick={() => router.push('/')} className="text-gray-500 hover:text-gray-700">
            ← Volver al inicio
          </button>
        </div>
      </div>
    </div>
  )
}
