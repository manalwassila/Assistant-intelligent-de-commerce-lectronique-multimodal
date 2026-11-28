import axios from 'axios'

const backendUrl = import.meta.env.VITE_BACKEND_URL ?? 'http://127.0.0.1:8012'

export const api = axios.create({
  baseURL: `${backendUrl.replace(/\/$/, '')}/api`,
  withCredentials: true,
})
