import { create } from 'zustand'
import type { CurrentUser } from '../types/auth'
import { getStoredUser, setStoredUser, clearStoredUser } from '../utils/auth'
import * as authApi from '../api/auth'
import { setCsrfToken } from '../api/request'

let authGeneration = 0

function nextAuthGeneration() {
  authGeneration += 1
  return authGeneration
}

function isCurrentAuthGeneration(generation: number) {
  return generation === authGeneration
}

interface AuthState {
  user: CurrentUser | null
  isAuthenticated: boolean
  loading: boolean
  initializing: boolean
  error: string | null
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  init: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  loading: false,
  initializing: true,
  error: null,

  login: async (username: string, password: string) => {
    const generation = nextAuthGeneration()
    set({ loading: true, error: null })
    try {
      const res = await authApi.login({ username, password })
      if (!isCurrentAuthGeneration(generation)) return
      setCsrfToken(res.csrf_token)
      setStoredUser(JSON.stringify(res.user))
      set({ user: res.user, isAuthenticated: true, loading: false })
    } catch (err: any) {
      if (!isCurrentAuthGeneration(generation)) return
      set({ loading: false, error: err.displayMessage || err.message || '登录失败' })
      throw err
    }
  },

  logout: async () => {
    const generation = nextAuthGeneration()
    clearStoredUser()
    set({ user: null, isAuthenticated: false, loading: false, initializing: false })
    try {
      await authApi.logout()
    } catch {
      // Ignore logout API errors; clear local state regardless
    }
    if (!isCurrentAuthGeneration(generation)) return
    setCsrfToken(undefined)
  },

  init: async () => {
    const generation = nextAuthGeneration()
    // Use cached user for display only; do NOT set isAuthenticated until server confirms
    const userStr = getStoredUser()
    if (userStr) {
      try {
        const user = JSON.parse(userStr)
        set({ user })
      } catch {
        clearStoredUser()
      }
    }
    // Verify session with server (httpOnly cookie sent automatically)
    try {
      const res = await authApi.getMe()
      if (!isCurrentAuthGeneration(generation)) return
      setStoredUser(JSON.stringify(res))
      set({ user: res, isAuthenticated: true, initializing: false })
    } catch {
      if (!isCurrentAuthGeneration(generation)) return
      clearStoredUser()
      set({ user: null, isAuthenticated: false, initializing: false })
    }
  },
}))
