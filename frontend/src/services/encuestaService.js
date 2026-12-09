import axios from 'axios'
import API_URL from './apiConfig'
export async function cargarEstablecimientos() {
  return (await axios.get(`${API_URL}/api/encuestas-atencion/establecimientos/`)).data
}
export async function registrarEncuesta(datos) {
  return (await axios.post(`${API_URL}/api/encuestas-atencion/`, datos)).data
}
