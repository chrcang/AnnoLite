import { describe, it, expect, beforeEach } from 'vitest'
import { getStoredUser, setStoredUser, clearStoredUser } from '../utils/auth'

beforeEach(() => {
  sessionStorage.clear()
})

describe('user storage', () => {
  it('returns null when no user stored', () => {
    expect(getStoredUser()).toBeNull()
  })

  it('stores and retrieves user string', () => {
    const userStr = JSON.stringify({ username: 'admin', role: 'admin' })
    setStoredUser(userStr)
    expect(getStoredUser()).toBe(userStr)
  })

  it('clears stored user', () => {
    setStoredUser('{"username":"test"}')
    clearStoredUser()
    expect(getStoredUser()).toBeNull()
  })
})
