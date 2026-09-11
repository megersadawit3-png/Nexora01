import api from './api'

export interface User {
  id: string
  organization_id: string
  branch_id: string | null
  department_id: string | null
  username: string
  email: string | null
  phone: string | null
  first_name: string
  last_name: string
  status: string
  is_superuser: boolean
  email_verified: boolean
  phone_verified: boolean
  last_login_at: string | null
  created_at: string
  updated_at: string
}

export interface PaginatedResponse<T> {
  success: boolean
  data: T[]
  meta: {
    page: number
    page_size: number
    total: number
    total_pages: number
  }
}

export const userService = {
  async list(params?: {
    page?: number
    page_size?: number
    search?: string
    status?: string
    branch_id?: string
    department_id?: string
  }): Promise<PaginatedResponse<User>> {
    const response = await api.get('/users', { params })
    return response.data
  },

  async get(id: string): Promise<User> {
    const response = await api.get(`/users/${id}`)
    return response.data.data
  },

  async create(payload: {
    username: string
    email?: string
    phone?: string
    password: string
    first_name: string
    last_name: string
    branch_id?: string
    department_id?: string
    role_ids?: string[]
    is_superuser?: boolean
  }): Promise<User> {
    const response = await api.post('/users', payload)
    return response.data.data
  },

  async update(id: string, payload: Partial<User>): Promise<User> {
    const response = await api.patch(`/users/${id}`, payload)
    return response.data.data
  },

  async deactivate(id: string): Promise<void> {
    await api.delete(`/users/${id}`)
  },
}
