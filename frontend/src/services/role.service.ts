import api from './api'

export interface Permission {
  id: string
  code: string
  name: string
  description: string | null
  module: string
}

export interface Role {
  id: string
  organization_id: string
  name: string
  description: string | null
  is_system: boolean
  status: string
  created_at: string
  updated_at: string
}

export interface RoleWithPermissions extends Role {
  permissions: Permission[]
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

export const roleService = {
  async list(params?: {
    page?: number
    page_size?: number
    search?: string
    status?: string
  }): Promise<PaginatedResponse<Role>> {
    const response = await api.get('/roles', { params })
    return response.data
  },

  async get(id: string): Promise<RoleWithPermissions> {
    const response = await api.get(`/roles/${id}`)
    return response.data.data
  },

  async create(payload: {
    name: string
    description?: string
    permission_ids?: string[]
  }): Promise<Role> {
    const response = await api.post('/roles', payload)
    return response.data.data
  },

  async update(id: string, payload: Partial<Role>): Promise<Role> {
    const response = await api.patch(`/roles/${id}`, payload)
    return response.data.data
  },

  async delete(id: string): Promise<void> {
    await api.delete(`/roles/${id}`)
  },

  async assignPermissions(id: string, permission_ids: string[]): Promise<RoleWithPermissions> {
    const response = await api.post(`/roles/${id}/permissions`, { permission_ids })
    return response.data.data
  },

  async listPermissions(): Promise<Permission[]> {
    const response = await api.get('/permissions')
    return response.data.data
  },
}
