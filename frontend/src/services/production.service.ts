import api from './api'

export interface ProductionMaterial {
  id: string
  material_product_id: string
  unit_id: string
  planned_quantity: number
  consumed_quantity: number
}

export interface ProductionOrder {
  id: string
  organization_id: string
  product_id: string
  formula_id: string
  warehouse_id: string
  output_unit_id: string
  order_number: string
  grn_number: string | null
  quantity_planned: number
  quantity_produced: number
  quantity_waste: number
  status: 'draft' | 'approved' | 'in_production' | 'completed' | 'cancelled'
  notes: string | null
  created_by: string
  approved_by: string | null
  completed_by: string | null
  approved_at: string | null
  started_at: string | null
  completed_at: string | null
  created_at: string
  updated_at: string
}

export interface ProductionOrderWithMaterials extends ProductionOrder {
  materials: ProductionMaterial[]
}

export interface MaterialRequirement {
  material_product_id: string
  material_name: string
  unit_id: string
  unit_symbol: string
  required_quantity: number
  available_quantity: number
  shortage_quantity: number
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

export const productionService = {
  async list(params?: {
    page?: number
    page_size?: number
    status?: string
    product_id?: string
    warehouse_id?: string
    grn_number?: string
  }): Promise<PaginatedResponse<ProductionOrder>> {
    const response = await api.get('/production-orders', { params })
    return response.data
  },

  async get(id: string): Promise<ProductionOrderWithMaterials> {
    const response = await api.get(`/production-orders/${id}`)
    return response.data.data
  },

  async create(payload: {
    product_id: string
    formula_id: string
    planned_quantity: number
    warehouse_id: string
    output_unit_id: string
    grn_number?: string
    notes?: string
  }): Promise<ProductionOrderWithMaterials> {
    const response = await api.post('/production-orders', payload)
    return response.data.data
  },

  async update(id: string, payload: Partial<ProductionOrder>): Promise<ProductionOrderWithMaterials> {
    const response = await api.patch(`/production-orders/${id}`, payload)
    return response.data.data
  },

  async getMaterials(id: string): Promise<MaterialRequirement[]> {
    const response = await api.get(`/production-orders/${id}/materials`)
    return response.data.data
  },

  async approve(id: string): Promise<ProductionOrder> {
    const response = await api.post(`/production-orders/${id}/approve`)
    return response.data.data
  },

  async start(id: string): Promise<ProductionOrder> {
    const response = await api.post(`/production-orders/${id}/start`)
    return response.data.data
  },

  async consumeMaterials(
    id: string,
    items: Array<{ material_product_id: string; quantity: number; unit_id: string }>,
  ): Promise<ProductionOrderWithMaterials> {
    const response = await api.post(`/production-orders/${id}/consume-materials`, { items })
    return response.data.data
  },

  async complete(
    id: string,
    payload: {
      actual_quantity: number
      waste_quantity?: number
      grn_number?: string
      notes?: string
    },
  ): Promise<ProductionOrderWithMaterials> {
    const response = await api.post(`/production-orders/${id}/complete`, payload)
    return response.data.data
  },

  async cancel(id: string): Promise<void> {
    await api.post(`/production-orders/${id}/cancel`)
  },
}
