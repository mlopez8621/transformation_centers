'use client'

import { FormEvent, useState } from 'react'
import { api } from '@/lib/api'

const campo = 'mt-1 w-full rounded-lg border border-gray-300 px-3 py-3 text-base'

/** Botón que abre el formulario para cambiar la contraseña propia. */
export default function CambiarClave() {
  const [abierto, setAbierto] = useState(false)
  const [clave, setClave] = useState({ actual: '', nueva: '', repetir: '' })
  const [mensaje, setMensaje] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)

  const guardar = async (event: FormEvent) => {
    event.preventDefault()
    setMensaje(null)
    if (clave.nueva !== clave.repetir) {
      setMensaje('Las dos contraseñas nuevas no coinciden.')
      return
    }
    setGuardando(true)
    try {
      await api.cambiarClave(clave.actual, clave.nueva)
      setClave({ actual: '', nueva: '', repetir: '' })
      setMensaje('Listo, tu contraseña cambió.')
    } catch (err) {
      setMensaje(err instanceof Error ? err.message : 'No se pudo cambiar la contraseña')
    } finally {
      setGuardando(false)
    }
  }

  return (
    <>
      <button type="button" onClick={() => setAbierto(!abierto)} className="text-sm font-medium text-gray-700">
        {abierto ? 'Cerrar' : 'Cambiar mi contraseña'}
      </button>
      {abierto && (
        <form onSubmit={guardar} className="mt-3 space-y-3">
          <label className="block text-sm text-gray-700">Contraseña actual
            <input required type="password" autoComplete="current-password" value={clave.actual} onChange={e => setClave({ ...clave, actual: e.target.value })} className={campo} />
          </label>
          <label className="block text-sm text-gray-700">Nueva contraseña
            <input required type="password" autoComplete="new-password" minLength={8} value={clave.nueva} onChange={e => setClave({ ...clave, nueva: e.target.value })} className={campo} />
          </label>
          <label className="block text-sm text-gray-700">Repite la nueva
            <input required type="password" autoComplete="new-password" value={clave.repetir} onChange={e => setClave({ ...clave, repetir: e.target.value })} className={campo} />
          </label>
          {mensaje && <p className="text-sm text-gray-700">{mensaje}</p>}
          <button type="submit" disabled={guardando} className="w-full rounded-lg bg-indigo-600 py-3 text-white disabled:opacity-60">
            {guardando ? 'Guardando...' : 'Guardar contraseña'}
          </button>
        </form>
      )}
    </>
  )
}
