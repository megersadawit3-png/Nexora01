import api from './api'

export interface Warehouse {
  id: string
  organization_id: string
  branch_id: string | null
  name: string
  code: string
  address: string | null
  status: string
  created_at: string
  updated_at: string
}

export interface StockBalance {
  id: string
  organization_id: string
  warehouse_id: string
  product_id: string
  quantity: number
  reserved_quantity: number
  updated_at: string
}

export interface StockMovement {
  id: string
  organization_id: string
  warehouse_id: string
  product_id: string
  unit_id: string
  movement_type: string
  quantity: number
  balance_after: number
  reference_type: string | null
  reference_id: string | null
  reference_number: string | null
  reason: string | null
  created_by: string
  created_at: string
}

export interface InventorySummary {
  total_products: number
  total_stock_quantity: number
  low_stock_count: number
  out_of_stock_count: number
  warehouse_count: number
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

export const inventoryService = {
  // Warehouses
  async listWarehouses(params?: {
    search?: string
    status?: string
    branch_id?: string
  }): Promise<Warehouse[]> {
    const response = await api.get('/warehouses', { params })
    return response.data.data
  },

  async getWarehouse(id: string): Promise<Warehouse> {
    const response = await api.get(`/warehouses/${id}`)
    return response.data.data
  },

  async createWarehouse(payload: Partial<Warehouse>): Promise<Warehouse> {
    const response = await api.post('/warehouses', payload)
    return response.data.data
  },

  async updateWarehouse(id: string, payload: Partial<Warehouse>): Promise<Warehouse> {
    const response = await api.patch(`/warehouses/${id}`, payload)
    return response.data.data
  },

  async deactivateWarehouse(id: string): Promise<void> {
    await api.delete(`/warehouses/${id}`)
  },

  // Stock
  async listStock(params?: {
    page?: number
    page_size?: number
    warehouse_id?: string
    product_id?: string
  }): Promise<PaginatedResponse<StockBalance>> {
    const response = await api.get('/stock', { params })
    return response.data
  },

  async getProductStock(productId: string): Promise<StockBalance[]> {
    const response = await api.get(`/products/${productId}/stock`)
    return response.data.data
  },

  // Movements
  async listMovements(params?: {
    page?: number
    page_size?: number
    product_id?: string
    warehouse_id?: string
    movement_type?: string
    reference_type?: string
    reference_id?: string
  }): Promise<PaginatedResponse<StockMovement>> {
    const response = await api.get('/stock-movements', { params })
    return response.data
  },

  // Receipts
  async createReceipt(payload: {
    warehouse_id: string
    reference_number?: string
    reason?: string
    items: Array<{ product_id: string; quantity: number; unit_id: string }>
  }): Promise<StockMovement[]> {
    const response = await api.post('/stock-receipts', payload)
    return response.data.data
  },

  // Adjustments
  async createAdjustment(payload: {
    warehouse_id: string
    reason: string
    items: Array<{ product_id: string; quantity: number; unit_id: string }>
  }): Promise<StockMovement[]> {
    const response = await api.post('/stock-adjustments', payload)
    return response.data.data
  },

  // Transfers
  async createTransfer(payload: {
    source_warehouse_id: string
    destination_warehouse_id: string
    reason?: string
    items: Array<{ product_id: string; quantity: number; unit_id: string }>
  }): Promise<StockMovement[]> {
    const response = await api.post('/stock-transfers', payload)
    return response.data.data
  },

  // Summary
  async getSummary(): Promise<InventorySummary> {
    const response = await api.get('/inventory/summary')
    return response.data.data
  },
}
