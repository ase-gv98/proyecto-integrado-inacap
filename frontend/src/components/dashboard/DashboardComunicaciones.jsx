import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import axios from 'axios'
import API_URL from '../../services/apiConfig'
import { Icon, Card, Panel, Bars, Columns } from './DashboardAdministrador'
import useDashboard from './useDashboard'
import './administrador.css'

function adminUrl() {
  try {
    const url = new URL(import.meta.env.VITE_WP_ADMIN_URL)
    return ['http:', 'https:'].includes(url.protocol) ? url.href.replace(/\/?$/, '/') : null
  } catch { return null }
}
const labels = { publish: 'Publicada', draft: 'Borrador', future: 'Programada' }
export default function DashboardComunicaciones({ usuario, onLogout }) {
  const [tab, setTab] = useState('Resumen')
  const [periodo, setPeriodo] = useState('all')
  const [metricas, setMetricas] = useState(null)
  const { datos, cargando, error } = useDashboard()
  const admin = adminUrl()
  const autorizado = datos?.rol === 'COMUNICACIONES'
  useEffect(() => {
    if (!autorizado) return
    const controller = new AbortController()
    setMetricas(null)
    axios.get(`${API_URL}/api/dashboard/comunicaciones/`, {params:{periodo}, signal:controller.signal, headers:{Authorization:`Bearer ${localStorage.getItem('oirs_access_token')}`}})
      .then(r=>setMetricas(r.data)).catch(()=>{if(!controller.signal.aborted)setMetricas({estado:'sin_conexion'})})
    return ()=>controller.abort()
  }, [autorizado, periodo])
  const links = [['Gestión de contenidos','settings',''],['Nueva publicación','clipboard','post-new.php'],['Biblioteca multimedia','building','upload.php']]
  const rows = [['Publicadas',metricas?.publicadas,'green'],['Borradores',metricas?.borradores,'amber'],['Programadas',metricas?.programadas,'blue']]
  return <div className="ad-shell">
    <header className="ad-header"><Icon name="building"/><div><b>Departamento de Salud Municipal</b><small>Padre Las Casas | Gestión de contenidos</small></div><Icon name="user"/></header>
    <nav className="ad-nav"><div><span>Comunicaciones</span><button onClick={onLogout}>Cerrar sesión</button></div><div role="tablist">{['Resumen','Contenidos'].map(t=><button key={t} role="tab" aria-selected={tab===t} className={tab===t?'selected':''} onClick={()=>setTab(t)}>{t}</button>)}</div></nav>
    <main className="ad-main"><h1>{tab==='Resumen'?'Bienvenido/a':'Gestión de contenidos'}</h1><p className="ad-muted">{usuario?.nombre || 'Funcionario'} · Comunicaciones institucionales</p>
      {cargando?<p>Verificando acceso…</p>:!autorizado?<p role="alert">{error || 'Acceso no autorizado.'}</p>:<>
      <h3>Accesos rápidos</h3><div className="ad-grid two">{links.map(([label,icon,path])=>admin?<a key={label} className="ad-quick" href={admin+path} target="_blank" rel="noopener noreferrer"><Icon name={icon}/>{label}</a>:<div key={label} className="ad-quick" aria-disabled="true"><Icon name={icon}/>{label} · No configurado</div>)}<Link className="ad-quick" to="/noticias"><Icon name="building"/>Ver noticias del portal</Link></div><hr/>
      <p className="ad-muted">Los accesos abren WordPress en otra pestaña. Utiliza HTTPS antes de ingresar credenciales.</p>
      <div className="ad-filters"><label>Período<select value={periodo} onChange={e=>setPeriodo(e.target.value)}><option value="all">Todos los períodos</option><option value="month">Este mes</option><option value="year">Este año</option></select></label></div>
      <p role="status" className="ad-muted">{!metricas?'Consultando WordPress…':metricas.estado==='conectado'?'Conexión con WordPress disponible':metricas.estado==='no_configurado'?'Conexión con WordPress pendiente de configuración':'Sin conexión con WordPress'}</p>
      {tab==='Resumen'&&<><h2>Indicadores de contenidos</h2><div className="ad-grid two"><Card title="Total (publicadas, borradores y programadas)" value={metricas?.total} icon="clipboard"/>{rows.map(([title,value,color])=><Card key={title} {...{title,value,color}} icon="clipboard"/>)}</div>
      <Panel title="Evolución mensual de publicaciones (últimos seis meses)"><Columns rows={metricas?.evolucion || []}/></Panel><Panel title="Distribución por estado"><Bars rows={rows.filter(r=>r[1]!=null).map(([label,total])=>({label,total}))}/>{metricas?.borradores==null&&<p className="ad-muted">Los estados privados requieren conexión autenticada mediante HTTPS.</p>}</Panel></>}
      <Panel title="Publicaciones recientes"><div className="ad-table"><table><thead><tr>{['Título','Fecha','Estado','Acción'].map(t=><th key={t}>{t}</th>)}</tr></thead><tbody>{(metricas?.recientes||[]).map(p=><tr key={p.id}><td>{p.titulo}</td><td>{p.fecha?.slice(0,10)}</td><td>{labels[p.estado]||p.estado}</td><td>{admin&&<a href={`${admin}post.php?post=${encodeURIComponent(p.id)}&action=edit`} target="_blank" rel="noopener noreferrer">Editar en WordPress</a>}</td></tr>)}</tbody></table></div>{!metricas?.recientes?.length&&<p className="ad-muted">{metricas?.estado==='conectado'?'No hay publicaciones para mostrar.':'Sin datos disponibles.'}</p>}</Panel>
      </>}
    </main><footer className="ad-footer">Departamento de Salud Municipal · Padre Las Casas</footer>
  </div>
}
