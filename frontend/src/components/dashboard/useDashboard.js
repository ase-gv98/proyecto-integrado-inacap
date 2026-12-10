import { useEffect, useState } from 'react'
import { cargarDashboard } from '../../services/dashboardService'
export default function useDashboard({ desde = '', hasta = '', departamento = '', refresh = '' } = {}) {
  const [resultado, setResultado] = useState({ datos: null, cargando: true, error: '' })
  useEffect(() => {
    const controller = new AbortController()
    setResultado({ datos: null, cargando: true, error: '' })
    cargarDashboard(Object.fromEntries(Object.entries({ desde, hasta, departamento }).filter(([, v]) => v)), controller.signal)
      .then(datos => setResultado({ datos, cargando: false, error: '' }))
      .catch(error => { if (!controller.signal.aborted) setResultado({ datos: null, cargando: false, error: error.response?.status === 401 ? 'Sesión expirada.' : 'No fue posible cargar los indicadores.' }) })
    return () => controller.abort()
  }, [desde, hasta, departamento, refresh])
  return resultado
}
