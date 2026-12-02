'use client'

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from 'react'
import { api, Conversacion, MensajeChat } from '@/lib/api'
import { fechaHora, hora } from '@/lib/formato'

interface Props {
  centro: string
  /** El administrador revisa todas las conversaciones del centro. */
  todas?: boolean
}

const CADA_MS = 8000

export default function Chat({ centro, todas = false }: Readonly<Props>) {
  const [conversaciones, setConversaciones] = useState<Conversacion[]>([])
  const [abierta, setAbierta] = useState<Conversacion | null>(null)
  const [mensajes, setMensajes] = useState<MensajeChat[]>([])
  const [texto, setTexto] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  const fin = useRef<HTMLDivElement>(null)
  const ultimoId = useRef(0)

  const cargarLista = async () => setConversaciones(await api.getConversaciones(centro, todas))

  useEffect(() => {
    cargarLista().catch(err => setError(err instanceof Error ? err.message : 'No se pudieron cargar los mensajes'))
    const intervalo = window.setInterval(() => { void cargarLista().catch(() => undefined) }, CADA_MS * 2)
    return () => window.clearInterval(intervalo)
  }, [centro, todas])

  const traerNuevos = async (conversacion: Conversacion) => {
    const nuevos = await api.getMensajes(centro, conversacion.id, ultimoId.current)
    if (nuevos.length === 0) return
    ultimoId.current = nuevos[nuevos.length - 1].id
    setMensajes(actuales => [...actuales, ...nuevos.filter(n => !actuales.some(a => a.id === n.id))])
  }

  useEffect(() => {
    if (!abierta) return
    ultimoId.current = 0
    setMensajes([])
    traerNuevos(abierta)
      .then(cargarLista)
      .catch(err => setError(err instanceof Error ? err.message : 'No se pudo abrir la conversación'))
    const intervalo = window.setInterval(() => { void traerNuevos(abierta).catch(() => undefined) }, CADA_MS)
    return () => window.clearInterval(intervalo)
  }, [abierta?.id])

  useEffect(() => {
    fin.current?.scrollIntoView({ block: 'end' })
  }, [mensajes.length])

  const enviar = async (event: FormEvent | KeyboardEvent<HTMLTextAreaElement>) => {
    event.preventDefault()
    if (!abierta || !texto.trim()) return
    setEnviando(true)
    setError(null)
    try {
      await api.enviarMensaje(centro, abierta.id, texto)
      setTexto('')
      await traerNuevos(abierta)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo enviar')
    } finally {
      setEnviando(false)
    }
  }

  if (abierta) {
    return (
      <div className="flex flex-col h-[70vh] rounded-xl bg-white shadow">
        <header className="flex items-center gap-3 border-b px-4 py-3">
          <button type="button" onClick={() => setAbierta(null)} className="text-gray-500">←</button>
          <div>
            <p className="font-semibold text-gray-900">{abierta.titulo}</p>
            <p className="text-xs text-gray-500">{abierta.tipo === 'GRUPO' ? 'Conversación de grupo' : 'Conversación directa'}</p>
          </div>
        </header>
        <div className="flex-1 overflow-y-auto px-4 py-3 space-y-2 bg-gray-50">
          {mensajes.length === 0 && <p className="text-center text-sm text-gray-400">Todavía no hay mensajes.</p>}
          {mensajes.map(m => (
            <div key={m.id} className={`flex ${m.propio ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm ${m.propio ? 'bg-indigo-600 text-white' : 'bg-white shadow text-gray-900'}`}>
                {!m.propio && abierta.tipo === 'GRUPO' && <p className="text-xs font-semibold text-indigo-700">{m.autor_nombre}</p>}
                <p className="whitespace-pre-line break-words">{m.texto}</p>
                <p className={`text-right text-[10px] ${m.propio ? 'text-indigo-200' : 'text-gray-400'}`} title={fechaHora(m.created_at)}>{hora(m.created_at)}</p>
              </div>
            </div>
          ))}
          <div ref={fin} />
        </div>
        {error && <p className="px-4 py-2 text-sm text-red-700">{error}</p>}
        {abierta.participa ? (
          <form onSubmit={enviar} className="flex gap-2 border-t p-3">
            <textarea rows={1} value={texto} onChange={e => setTexto(e.target.value)} placeholder="Escribe un mensaje"
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); void enviar(e) } }}
              className="flex-1 resize-none rounded-2xl border border-gray-300 px-3 py-2 text-sm" />
            <button type="submit" disabled={enviando || !texto.trim()} className="rounded-full bg-indigo-600 px-4 text-sm text-white disabled:opacity-50">Enviar</button>
          </form>
        ) : (
          <p className="border-t px-4 py-3 text-xs text-gray-500">Solo lectura: no participas en esta conversación.</p>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {conversaciones.length === 0 ? (
        <p className="rounded-xl bg-white shadow p-4 text-sm text-gray-600">
          No hay conversaciones todavía. Aparecen cuando el estudiante tiene staff asignado.
        </p>
      ) : (
        <ul className="rounded-xl bg-white shadow divide-y">
          {conversaciones.map(c => (
            <li key={c.id}>
              <button type="button" onClick={() => setAbierta(c)} className="w-full px-4 py-3 text-left hover:bg-gray-50 flex justify-between gap-3">
                <span className="min-w-0">
                  <span className="block font-medium text-gray-900 truncate">{c.titulo}</span>
                  <span className="block text-sm text-gray-500 truncate">
                    {c.ultimo_mensaje ? `${c.ultimo_mensaje.propio ? 'Tú' : c.ultimo_mensaje.autor_nombre}: ${c.ultimo_mensaje.texto}` : c.course_name}
                  </span>
                </span>
                {c.sin_leer > 0 && (
                  <span className="self-center rounded-full bg-indigo-600 px-2 py-0.5 text-xs font-semibold text-white">{c.sin_leer}</span>
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
