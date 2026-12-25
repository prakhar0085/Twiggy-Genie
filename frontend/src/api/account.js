import { request } from './client.js'

export const getMe = () => request('/api/me/profile')
export const saveProfile = (profile) =>
  request('/api/me/profile', { method: 'PUT', body: profile })

export const signup = (email, password, profile) =>
  request('/api/auth/signup', { method: 'POST', body: { email, password, profile } })
export const login = (email, password) =>
  request('/api/auth/login', { method: 'POST', body: { email, password } })
export const logout = () => request('/api/auth/logout', { method: 'POST' })

export const createMcpToken = () => request('/api/me/tokens', { method: 'POST' })
export const revokeMcpTokens = () => request('/api/me/tokens', { method: 'DELETE' })
