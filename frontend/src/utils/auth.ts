const USER_KEY = 'annolite_user'

export function getStoredUser(): string | null {
  return sessionStorage.getItem(USER_KEY)
}

export function setStoredUser(user: string): void {
  sessionStorage.setItem(USER_KEY, user)
}

export function clearStoredUser(): void {
  sessionStorage.removeItem(USER_KEY)
}
