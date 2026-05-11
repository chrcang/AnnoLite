import request from './request'
import type { LoginRequest, LoginResponse, CurrentUser } from '../types/auth'

export function login(data: LoginRequest): Promise<LoginResponse> {
  return request.post('/auth/login', data)
}

export function logout(): Promise<void> {
  return request.post('/auth/logout')
}

export function getMe(): Promise<CurrentUser> {
  return request.get('/auth/me')
}
