import api from './api'

export interface Organization {
  id: string
  name: string
  legal_name: string | null
  code: string
  email: string | null
  phone: string | null
  address: string | null
  country: string | null
  timezone: string
  currency: string
  status: string
  created_at: string
  updated_at: string
}

export interface Branch {
  id: string
  organization_id: string
  name: string
  code: string
  address: string | null
  phone: string | null
  status: string
  created_at: string
  updated_at: string
}

export interface Department {
  id: string
  organization_id: string
  branch_id: string | null
  parent_department_id: string | null
  name: string
  code: string
  description: string | null
  status: string
  created_at: string
  updated_at: string
}

export interface OrganizationStructure {
  organization: Organization
  branches: Branch[]
  departments: Department[]
}

export const organizationService = {
  async get(id: string): Promise<Organization> {
    const response = await api.get(`/organizations/${id}`)
    return response.data.data
  },

  async update(id: string, payload: Partial<Organization>): Promise<Organization> {
    const response = await api.patch(`/organizations/${id}`, payload)
    return response.data.data
  },

  // Branches
  async listBranches(params?: {
    search?: string
    status?: string
  }): Promise<Branch[]> {
    const response = await api.get('/branches', { params })
    return response.data.data
  },

  async createBranch(payload: Partial<Branch>): Promise<Branch> {
    const response = await api.post('/branches', payload)
    return response.data.data
  },

  async updateBranch(id: string, payload: Partial<Branch>): Promise<Branch> {
    const response = await api.patch(`/branches/${id}`, payload)
    return response.data.data
  },

  async deactivateBranch(id: string): Promise<void> {
    await api.delete(`/branches/${id}`)
  },

  // Departments
  async listDepartments(params?: {
    branch_id?: string
    search?: string
    status?: string
  }): Promise<Department[]> {
    const response = await api.get('/departments', { params })
    return response.data.data
  },

  async createDepartment(payload: Partial<Department>): Promise<Department> {
    const response = await api.post('/departments', payload)
    return response.data.data
  },

  async updateDepartment(id: string, payload: Partial<Department>): Promise<Department> {
    const response = await api.patch(`/departments/${id}`, payload)
    return response.data.data
  },

  async deactivateDepartment(id: string): Promise<void> {
    await api.delete(`/departments/${id}`)
  },

  // Structure
  async getStructure(): Promise<OrganizationStructure> {
    const response = await api.get('/organization/structure')
    return response.data.data
  },
}
