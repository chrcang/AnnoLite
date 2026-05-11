import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { CurrentUser } from '../types/auth'
import { getStoredUser, setStoredUser } from '../utils/auth'
import * as authApi from '../api/auth'
import { useAuthStore } from '../stores/authStore'

vi.mock('../api/auth', () => ({
  login: vi.fn(),
  logout: vi.fn(),
  getMe: vi.fn(),
}))

const user: CurrentUser = {
  id: 1,
  username: 'admin',
  display_name: 'Admin',
  role: 'admin',
  is_active: true,
}

beforeEach(() => {
  sessionStorage.clear()
  vi.clearAllMocks()
  useAuthStore.setState({
    user: null,
    isAuthenticated: false,
    loading: false,
    initializing: true,
    error: null,
  })
})

describe('auth store', () => {
  it('ignores an in-flight init response after logout', async () => {
    let resolveGetMe!: (value: CurrentUser) => void
    vi.mocked(authApi.getMe).mockReturnValue(new Promise((resolve) => {
      resolveGetMe = resolve
    }))
    vi.mocked(authApi.logout).mockResolvedValue(undefined)
    setStoredUser(JSON.stringify(user))

    const initPromise = useAuthStore.getState().init()
    expect(useAuthStore.getState().user).toEqual(user)

    await useAuthStore.getState().logout()
    expect(useAuthStore.getState().isAuthenticated).toBe(false)
    expect(useAuthStore.getState().user).toBeNull()
    expect(getStoredUser()).toBeNull()

    resolveGetMe(user)
    await initPromise

    expect(useAuthStore.getState().isAuthenticated).toBe(false)
    expect(useAuthStore.getState().user).toBeNull()
    expect(getStoredUser()).toBeNull()
  })
})
