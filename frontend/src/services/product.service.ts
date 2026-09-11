import api from './api'

export interface Product {
  id: string
  organization_id: string
  category_id: string | null
  unit_id: string
  code: string
  name: string
  description: string | null
  product_type: 'finished' | 'material' | 'both'
  min_stock_level: number | null
  max_stock_level: number | null
  reorder_level: number | null
  status: string
  created_at: string
  updated_at: string
}

export interface ProductCategory {
  id: string
  organization_id: string
  parent_id: string | null
  name: string
  code: string
  description: string | null
  status: string
  created_at: string
  updated_at: string
}

export interface Unit {
  id: string
  organization_id: string
  name: string
  symbol: string
  conversion_factor: number | null
  status: string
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

export const productService = {
  // Products
  async list(params?: {
    page?: number
    page_size?: number
    search?: string
    status?: string
    category_id?: string
    product_type?: string
  }): Promise<PaginatedResponse<Product>> {
    const response = await api.get('/products', { params })
    return response.data
  },

  async get(id: string): Promise<Product> {
    const response = await api.get(`/products/${id}`)
    return response.data.data
  },

  async create(payload: Partial<Product>): Promise<Product> {
    const response = await api.post('/products', payload)
    return response.data.data
  },

  async update(id: string, payload: Partial<Product>): Promise<Product> {
    const response = await api.patch(`/products/${id}`, payload)
    return response.data.data
  },

  async deactivate(id: string): Promise<void> {
    await api.delete(`/products/${id}`)
  },

  // Categories
  async listCategories(params?: {
    search?: string
    status?: string
  }): Promise<ProductCategory[]> {
    const response = await api.get('/product-categories', { params })
    return response.data.data
  },

  async createCategory(payload: Partial<ProductCategory>): Promise<ProductCategory> {
    const response = await api.post('/product-categories', payload)
    return response.data.data
  },

  // Units
  async listUnits(params?: {
    search?: string
    status?: string
  }): Promise<Unit[]> {
    const response = await api.get('/units', { params })
    return response.data.data
  },

  async createUnit(payload: Partial<Unit>): Promise<Unit> {
    const response = await api.post('/units', payload)
    return response.data.data
  },
}
