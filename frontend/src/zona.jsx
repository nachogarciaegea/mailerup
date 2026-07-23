import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import api from './api'
import { getZonaActivaId, setZonaActivaId } from './zonaActiva'

const ZonaCtx = createContext(null)

export function ZonaProvider({ children }) {
  const [zonas, setZonas] = useState([])
  const [zonaId, setZonaId] = useState(getZonaActivaId())
  const [loading, setLoading] = useState(true)

  const cargar = useCallback(async () => {
    try {
      const r = await api.get('/zonas/')
      const lista = r.data?.results ?? r.data ?? []
      setZonas(lista)

      // Si la zona guardada ya no existe (o no había ninguna), usa la primera.
      const sigueValida = lista.some((z) => String(z.id) === String(getZonaActivaId()))
      if (!sigueValida && lista.length > 0) {
        setZonaActivaId(lista[0].id)
        setZonaId(String(lista[0].id))
      }
    } catch {
      // Sin zonas disponibles la app sigue funcionando: el backend cae en la
      // zona por defecto cuando no se envía el parámetro.
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { cargar() }, [cargar])

  function cambiarZona(id) {
    setZonaActivaId(id)
    setZonaId(String(id))
    // Recarga para que todas las vistas pidan los datos de la nueva zona.
    window.location.reload()
  }

  const zonaActual = zonas.find((z) => String(z.id) === String(zonaId)) || null

  return (
    <ZonaCtx.Provider value={{ zonas, zonaId, zonaActual, cambiarZona, recargarZonas: cargar, loading }}>
      {children}
    </ZonaCtx.Provider>
  )
}

export const useZona = () => useContext(ZonaCtx)
