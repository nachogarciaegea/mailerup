// Zona activa fuera de React, para que el interceptor de axios pueda leerla
// sin depender del árbol de componentes. El contexto de React (zona.jsx) es
// quien la escribe; aquí solo vive el valor y su persistencia.

const CLAVE = 'mailerup:zona'

let zonaActivaId = null
try {
  zonaActivaId = localStorage.getItem(CLAVE) || null
} catch {
  // localStorage puede no estar disponible (modo privado, iframes…)
}

export function getZonaActivaId() {
  return zonaActivaId
}

export function setZonaActivaId(id) {
  zonaActivaId = id ? String(id) : null
  try {
    if (zonaActivaId) localStorage.setItem(CLAVE, zonaActivaId)
    else localStorage.removeItem(CLAVE)
  } catch {
    // Sin persistencia: la zona vale solo para esta pestaña.
  }
}
