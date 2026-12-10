export default function TarjetaIndicador({ titulo, valor, unidad = '', detalle }) {
  return <div className="card h-100 shadow-sm"><div className="card-body">
    <div className="text-secondary">{titulo}</div>
    <div className="fs-3 fw-bold">{valor == null ? 'Sin datos' : `${valor}${unidad}`}</div>
    {detalle && <small className="text-secondary">{detalle}</small>}
  </div></div>
}
