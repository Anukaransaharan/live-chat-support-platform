import axios from 'axios'

const host = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '').replace(/\/api\/v1$/, '')
const api = axios.create({
  baseURL: host + '/api/v1',
  timeout: 10000,
})

export function conversationSocket(id, token) {
  const url = new URL(api.getUri({ url: '/ws/conversations/' + id }), window.location.href)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.searchParams.set('token', token)
  return new WebSocket(url)
}

export async function login(email, password) {
  const { data } = await api.post('/auth/login', { email, password })
  return data
}

function authorized(token, signal) {
  return { headers: { Authorization: `Bearer ${token}` }, signal }
}

export async function getCurrentUser(token, signal) {
  const { data } = await api.get('/auth/me', authorized(token, signal))
  return data
}

export async function getPresence(token, signal) {
  const { data } = await api.get('/presence/me', authorized(token, signal))
  return data.status
}

export async function updatePresence(token, status) {
  const { data } = await api.patch('/presence/me', { status }, authorized(token))
  return data.status
}

export async function getInboxes(token, signal) {
  const { data } = await api.get('/inboxes', authorized(token, signal))
  return data.map(({ id, name }) => ({ id, name }))
}

export async function staffRequest(token, method, url, data, signal) {
  const response = await api.request({ ...authorized(token, signal), method, url, data })
  return response.data
}

export { staffRequest as adminRequest }

export function errorText(error) {
  const detail = error.response?.data?.detail
  if (Array.isArray(detail)) {
    return detail.map(item => [item.loc[1]?.replaceAll('_', ' '), item.msg].filter(Boolean).join(' — ')).join(' ')
  }
  return typeof detail === 'string' ? detail : 'Request failed. Check your connection and try again.'
}
