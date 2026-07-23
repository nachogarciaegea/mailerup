import { Layers } from 'lucide-react'
import { useZona } from '../zona.jsx'

/**
 * Selector del proyecto de newsletter (zona) sobre el que se trabaja.
 * Al cambiarlo, todas las vistas pasan a mostrar los datos de esa zona.
 */
export default function ZonaSelector() {
  const { zonas, zonaId, cambiarZona, loading } = useZona() || {}

  // Con una sola zona el selector no aporta nada: se oculta para no meter
  // ruido a quien use MailerUp para una única newsletter.
  if (loading || !zonas || zonas.length < 2) return null

  return (
    <div className="border-b border-gray-200 dark:border-slate-700 px-3 py-2.5">
      <label
        htmlFor="zona-activa"
        className="mb-1 flex items-center gap-1.5 px-1 text-[11px] font-medium uppercase tracking-wide text-gray-400 dark:text-slate-500"
      >
        <Layers className="h-3.5 w-3.5" />
        Zona
      </label>
      <select
        id="zona-activa"
        value={zonaId || ''}
        onChange={(e) => cambiarZona(e.target.value)}
        className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm font-medium text-gray-700 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
      >
        {zonas.map((z) => (
          <option key={z.id} value={z.id}>
            {z.name}
          </option>
        ))}
      </select>
    </div>
  )
}
