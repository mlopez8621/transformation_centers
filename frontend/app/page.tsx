import Link from 'next/link'
import { 
  BuildingOfficeIcon, 
  AcademicCapIcon, 
  ShieldCheckIcon,
  ArrowRightIcon
} from '@heroicons/react/24/outline'

export default function Home() {
  const features = [
    {
      name: 'Para Centros',
      description: 'Gestiona tu centro de transformación digital',
      icon: BuildingOfficeIcon,
      href: '/center/login',
      color: 'bg-blue-500',
      buttonText: 'Acceder Centro'
    },
    {
      name: 'Registrar Centro',
      description: 'Únete a nuestra plataforma',
      icon: AcademicCapIcon,
      href: '/register',
      color: 'bg-green-500',
      buttonText: 'Registrarse'
    },
    {
      name: 'Administración',
      description: 'Panel de administración principal',
      icon: ShieldCheckIcon,
      href: '/admin/login',
      color: 'bg-red-500',
      buttonText: 'Acceso Admin'
    }
  ]

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <h1 className="text-3xl font-bold text-gray-900">
                Centros de Transformación
              </h1>
            </div>
            <nav className="flex space-x-8">
              <Link href="/center/login" className="text-gray-500 hover:text-gray-900">
                Acceso Centro
              </Link>
              <Link href="/admin/login" className="text-red-600 hover:text-red-800 font-medium">
                Admin
              </Link>
              <Link href="/register" className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors">
                Registrar Centro
              </Link>
            </nav>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center mb-16">
          <h1 className="text-5xl font-bold text-gray-900 mb-6">
            Plataforma de Gestión para
            <span className="text-blue-600"> Centros de Transformación</span>
          </h1>
          <p className="text-xl text-gray-600 max-w-3xl mx-auto mb-8">
            Gestiona eficientemente tu centro de transformación digital. 
            Administra programas, cursos, estudiantes y más desde una plataforma centralizada.
          </p>
        </div>

        {/* Features */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-16">
          {features.map((feature) => (
            <div key={feature.name} className="bg-white rounded-xl shadow-lg p-8 hover:shadow-xl transition-shadow duration-300">
              <div className="flex items-center mb-6">
                <div className={`p-4 rounded-lg ${feature.color}`}>
                  <feature.icon className="h-8 w-8 text-white" />
                </div>
                <h3 className="ml-4 text-2xl font-semibold text-gray-900">
                  {feature.name}
                </h3>
              </div>
              <p className="text-gray-600 mb-6 text-lg">{feature.description}</p>
              <Link
                href={feature.href}
                className={`inline-flex items-center px-6 py-3 rounded-lg text-white font-medium hover:opacity-90 transition-opacity ${feature.color}`}
              >
                {feature.buttonText}
                <ArrowRightIcon className="ml-2 h-5 w-5" />
              </Link>
            </div>
          ))}
        </div>

        {/* Benefits Section */}
        <div className="bg-white rounded-xl shadow-lg p-8 mb-16">
          <h2 className="text-3xl font-bold text-gray-900 mb-8 text-center">
            ¿Por qué elegir nuestra plataforma?
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            <div className="text-center">
              <div className="bg-blue-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
                <BuildingOfficeIcon className="h-8 w-8 text-blue-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">Gestión Centralizada</h3>
              <p className="text-gray-600">Todo en un solo lugar</p>
            </div>
            <div className="text-center">
              <div className="bg-green-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
                <AcademicCapIcon className="h-8 w-8 text-green-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">Programas Flexibles</h3>
              <p className="text-gray-600">Adapta tus cursos</p>
            </div>
            <div className="text-center">
              <div className="bg-purple-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
                <ShieldCheckIcon className="h-8 w-8 text-purple-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">Seguro y Confiable</h3>
              <p className="text-gray-600">Datos protegidos</p>
            </div>
            <div className="text-center">
              <div className="bg-orange-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
                <ArrowRightIcon className="h-8 w-8 text-orange-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">Fácil de Usar</h3>
              <p className="text-gray-600">Interfaz intuitiva</p>
            </div>
          </div>
        </div>

        {/* CTA Section */}
        <div className="text-center bg-blue-600 rounded-xl p-12 text-white">
          <h2 className="text-3xl font-bold mb-4">
            ¿Listo para comenzar?
          </h2>
          <p className="text-xl mb-8 opacity-90">
            Únete a nuestra plataforma y comienza a gestionar tu centro de transformación
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              href="/register"
              className="bg-white text-blue-600 px-8 py-3 rounded-lg font-semibold hover:bg-gray-100 transition-colors"
            >
              Registrar Centro
            </Link>
            <Link
              href="/center/login"
              className="border-2 border-white text-white px-8 py-3 rounded-lg font-semibold hover:bg-white hover:text-blue-600 transition-colors"
            >
              Acceder Centro
            </Link>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-gray-800 text-white py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <p className="text-gray-400">
              © 2024 Centros de Transformación. Todos los derechos reservados.
            </p>
          </div>
        </div>
      </footer>
    </div>
  )
}