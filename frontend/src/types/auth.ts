export interface CurrentUser {
  id: number
  username: string
  display_name: string | null
  role: 'admin' | 'annotator'
  is_active: boolean
}

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  user: CurrentUser
  csrf_token: string
}
