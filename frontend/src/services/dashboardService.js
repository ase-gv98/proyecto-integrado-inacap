import axios from 'axios'
import API_URL from './apiConfig'
export async function cargarDashboard(params = {}, signal) {
  return (await axios.get(`${API_URL}/api/dashboard/`, {
    params, signal, headers: { Authorization: `Bearer ${localStorage.getItem('oirs_access_token')}` },
  })).data
}
