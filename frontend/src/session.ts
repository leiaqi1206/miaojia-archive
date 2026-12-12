import { ref } from 'vue'
import { api, clearToken, setUnauthorizedHandler, writeToken } from './api'
import type { User } from './types'

export const currentUser = ref<User | null>(null)
export const authReady = ref(false)

export function userDisplayName(user: User | null | undefined): string {
  if (!user) return ''
  const nick = (user.nickname ?? '').trim()
  return nick || user.username
}

export function saveSession(token: string, user: User) {
  writeToken(token)
  currentUser.value = user
}

export function clearSession() {
  clearToken()
  currentUser.value = null
}

export async function restoreSession() {
  setUnauthorizedHandler(clearSession)
  if (!localStorage.getItem('miaojia-session-token')) {
    currentUser.value = null
    authReady.value = true
    return
  }
  try {
    currentUser.value = await api<User>('/api/auth/me')
  } catch {
    clearSession()
  } finally {
    authReady.value = true
  }
}
