import request from './request'
import type { UserItem, UserCreateParams } from '../types/user'

interface PagedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export function getUsers(params: { page?: number; page_size?: number; role?: string; keyword?: string }, signal?: AbortSignal): Promise<PagedResponse<UserItem>> {
  return request.get('/users', { params, signal })
}

export function createUser(data: UserCreateParams): Promise<UserItem> {
  return request.post('/users', data)
}

export function updateUserStatus(id: number, is_active: boolean): Promise<UserItem> {
  return request.patch(`/users/${id}/status`, { is_active })
}
