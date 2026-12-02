interface Serie {
  etiqueta: string
  color: string
  puntajes: Record<string, number>
}

interface Props {
  aspectos: { id: number | string; nombre: string }[]
  series: Serie[]
  maximo: number
}

const TAMANO = 360
const CENTRO = TAMANO / 2
const RADIO = 120

function punto(indice: number, total: number, fraccion: number) {
  const angulo = (2 * Math.PI * indice) / total - Math.PI / 2
  return [CENTRO + Math.cos(angulo) * RADIO * fraccion, CENTRO + Math.sin(angulo) * RADIO * fraccion]
}

/** Un eje por aspecto; el puntaje marca qué tan lejos llega la cometa en ese eje. */
export default function Cometa({ aspectos, series, maximo }: Readonly<Props>) {
  const total = aspectos.length
  if (total < 3) return <p className="text-sm text-gray-500">La cometa necesita al menos tres aspectos.</p>

  const anillos = [0.25, 0.5, 0.75, 1]
  const poligono = (fraccion: (indice: number) => number) =>
    aspectos.map((_, i) => punto(i, total, fraccion(i)).join(',')).join(' ')

  return (
    <figure className="space-y-2">
      <svg viewBox={`0 0 ${TAMANO} ${TAMANO}`} className="w-full max-w-sm mx-auto" role="img" aria-label="Cometa de la rueda de la vida">
        {anillos.map(fraccion => (
          <polygon key={fraccion} points={poligono(() => fraccion)} fill="none" stroke="#e5e7eb" strokeWidth={1} />
        ))}
        {aspectos.map((aspecto, i) => {
          const [x, y] = punto(i, total, 1)
          const [tx, ty] = punto(i, total, 1.18)
          return (
            <g key={aspecto.id}>
              <line x1={CENTRO} y1={CENTRO} x2={x} y2={y} stroke="#d1d5db" strokeWidth={1} />
              <text x={tx} y={ty} fontSize={11} textAnchor={Math.abs(tx - CENTRO) < 5 ? 'middle' : tx > CENTRO ? 'start' : 'end'} dominantBaseline="middle" fill="#374151">
                {aspecto.nombre.length > 18 ? `${aspecto.nombre.slice(0, 17)}…` : aspecto.nombre}
              </text>
            </g>
          )
        })}
        {[...series].reverse().map(serie => (
          <polygon
            key={serie.etiqueta}
            points={poligono(i => (serie.puntajes[String(aspectos[i].id)] ?? 0) / maximo)}
            fill={serie.color}
            fillOpacity={0.25}
            stroke={serie.color}
            strokeWidth={2}
          />
        ))}
      </svg>
      {series.length > 0 && (
        <figcaption className="flex flex-wrap justify-center gap-4 text-xs text-gray-600">
          {series.map(serie => (
            <span key={serie.etiqueta} className="flex items-center gap-1">
              <span className="inline-block h-3 w-3 rounded-sm" style={{ backgroundColor: serie.color }} />
              {serie.etiqueta}
            </span>
          ))}
        </figcaption>
      )}
    </figure>
  )
}
