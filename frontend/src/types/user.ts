export interface UserItem {
  id: number
  username: string
  display_name: string | null
  role: 'admin' | 'annotator'
  is_active: boolean
}

export interface UserCreateParams {
  username: string
  password: string
  display_name?: string
  role: 'admin' | 'annotator'
}
