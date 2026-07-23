import { useState } from 'react'
import { Layers, Plus, Trash2 } from 'lucide-react'
import api from '../api'
import { useZona } from '../zona.jsx'

/**
 * Gestión de zonas (proyectos de newsletter) desde Ajustes.
 *
 * Cada zona tiene su propio remitente y su pie de correo; los suscriptores y
 * las campañas de una zona no se mezclan con los de otra.
 */
export default function ZonasSettings() {
  const { zonas, zonaId, recargarZonas, cambiarZona } = useZona() || {}
  const [nueva, setNueva] = useState({ name: '', from_name: '', from_email: '' })
  const [editando, setEditando] = useState(null)
  const [msg, setMsg] = useState('')
  const [guardando, setGuardando] = useState(false)

  async function crear(e) {
    e.preventDefault()
    if (!nueva.name.trim()) return
    setGuardando(true)
    setMsg('')
    try {
      await api.post('/zonas/', nueva)
      setNueva({ name: '', from_name: '', from_email: '' })
      await recargarZonas?.()
      setMsg('Zona creada.')
    } catch (err) {
      setMsg(err.response?.data?.detail || 'No se pudo crear la zona.')
    } finally {
      setGuardando(false)
    }
  }

  async function guardar(zona) {
    setGuardando(true)
    setMsg('')
    try {
      await api.patch(`/zonas/${zona.id}/`, {
        name: zona.name,
        from_name: zona.from_name,
        from_email: zona.from_email,
        footer_company: zona.footer_company,
        footer_address: zona.footer_address,
      })
      setEditando(null)
      await recargarZonas?.()
      setMsg('Zona guardada.')
    } catch (err) {
      setMsg(err.response?.data?.detail || 'No se pudo guardar.')
    } finally {
      setGuardando(false)
    }
  }

  async function eliminar(zona) {
    if (!window.confirm(
      `¿Eliminar la zona "${zona.name}"?\n\nSe borrarán sus suscriptores, campañas, formularios y automatizaciones. Esta acción no se puede deshacer.`
    )) return
    setMsg('')
    try {
      await api.delete(`/zonas/${zona.id}/`)
      await recargarZonas?.()
      setMsg('Zona eliminada.')
    } catch (err) {
      setMsg(err.response?.data?.detail || 'No se pudo eliminar.')
    }
  }

  const lista = zonas || []

  return (
    <section className="card p-6 space-y-4">
      <div className="flex items-center gap-2">
        <Layers className="h-5 w-5 text-gray-400 dark:text-slate-500" />
        <h2 className="font-semibold">Zonas</h2>
      </div>
      <p className="text-sm text-gray-500 dark:text-slate-400">
        Cada zona es un proyecto de newsletter independiente, con su remitente y
        sus suscriptores. Útil si gestionas varias marcas desde la misma cuenta.
      </p>

      {msg && <p className="text-sm text-primary-600 dark:text-primary-400">{msg}</p>}

      <div className="space-y-3">
        {lista.map((z) =>
          editando === z.id ? (
            <ZonaEditor
              key={z.id}
              zona={z}
              guardando={guardando}
              onGuardar={guardar}
              onCancelar={() => setEditando(null)}
            />
          ) : (
            <div
              key={z.id}
              className="flex items-center justify-between gap-3 rounded-lg border border-gray-200 p-3 dark:border-slate-700"
            >
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium truncate">{z.name}</span>
                  {String(z.id) === String(zonaId) && (
                    <span className="badge bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-300">
                      activa
                    </span>
                  )}
                </div>
                <div className="text-xs text-gray-500 dark:text-slate-400 truncate">
                  {z.from_email || 'sin remitente'} · {z.subscriber_count} suscriptores ·{' '}
                  {z.campaign_count} campañas
                </div>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                {String(z.id) !== String(zonaId) && (
                  <button className="btn-secondary text-sm" onClick={() => cambiarZona(z.id)}>
                    Usar
                  </button>
                )}
                <button className="btn-secondary text-sm" onClick={() => setEditando(z.id)}>
                  Editar
                </button>
                <button
                  className="text-gray-400 hover:text-red-600 dark:hover:text-red-400"
                  aria-label={`Eliminar la zona ${z.name}`}
                  onClick={() => eliminar(z)}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          )
        )}
      </div>

      <form onSubmit={crear} className="border-t border-gray-200 dark:border-slate-700 pt-4 space-y-3">
        <h3 className="text-sm font-medium">Nueva zona</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="label">Nombre</label>
            <input
              className="input"
              value={nueva.name}
              onChange={(e) => setNueva({ ...nueva, name: e.target.value })}
              placeholder="Ej: Newsletter de la tienda"
            />
          </div>
          <div>
            <label className="label">Nombre del remitente</label>
            <input
              className="input"
              value={nueva.from_name}
              onChange={(e) => setNueva({ ...nueva, from_name: e.target.value })}
              placeholder="Ej: 0xTHUG"
            />
          </div>
          <div>
            <label className="label">Email del remitente</label>
            <input
              className="input"
              type="email"
              value={nueva.from_email}
              onChange={(e) => setNueva({ ...nueva, from_email: e.target.value })}
              placeholder="hola@tudominio.com"
            />
          </div>
        </div>
        <button className="btn-primary inline-flex items-center gap-2" disabled={guardando}>
          <Plus className="h-4 w-4" />
          Crear zona
        </button>
      </form>
    </section>
  )
}

function ZonaEditor({ zona, guardando, onGuardar, onCancelar }) {
  const [datos, setDatos] = useState({ ...zona })
  const set = (k, v) => setDatos({ ...datos, [k]: v })

  return (
    <div className="rounded-lg border border-primary-200 p-3 space-y-3 dark:border-primary-900/50">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <label className="label">Nombre</label>
          <input className="input" value={datos.name || ''} onChange={(e) => set('name', e.target.value)} />
        </div>
        <div>
          <label className="label">Nombre del remitente</label>
          <input className="input" value={datos.from_name || ''} onChange={(e) => set('from_name', e.target.value)} />
        </div>
        <div>
          <label className="label">Email del remitente</label>
          <input className="input" type="email" value={datos.from_email || ''} onChange={(e) => set('from_email', e.target.value)} />
        </div>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label className="label">Empresa (pie)</label>
          <input className="input" value={datos.footer_company || ''} onChange={(e) => set('footer_company', e.target.value)} />
        </div>
        <div>
          <label className="label">Dirección (pie)</label>
          <input className="input" value={datos.footer_address || ''} onChange={(e) => set('footer_address', e.target.value)} />
        </div>
      </div>
      <div className="flex gap-2">
        <button className="btn-primary text-sm" disabled={guardando} onClick={() => onGuardar(datos)}>
          Guardar
        </button>
        <button className="btn-secondary text-sm" onClick={onCancelar}>
          Cancelar
        </button>
      </div>
    </div>
  )
}
