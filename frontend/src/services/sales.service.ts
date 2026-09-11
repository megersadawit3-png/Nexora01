import api from './api'

export interface Customer {
  id: string
  organization_id: string
  code: string
  name: string
  contact_person: string | null
  phone: string | null
  email: string | null
  address: string | null
  tax_id: string | null
  credit_limit: number
  payment_terms: string | null
  status: string
  created_at: string
  updated_at: string
}

export interface SalesOrderItem {
  id: string
  product_id: string
  unit_id: string
  quantity: number
  unit_price: number
  line_total: number
}

export interface SalesOrder {
  id: string
  organization_id: string
  customer_id: string | null
  warehouse_id: string
  order_number: string
  status: 'draft' | 'confirmed' | 'completed' | 'cancelled'
  subtotal: number
  discount: number
  tax: number
  total_amount: number
  notes: string | null
  created_by: string
  confirmed_by: string | null
  completed_by: string | null
  confirmed_at: string | null
  completed_at: string | null
  created_at: string
  updated_at: string
}

export interface SalesOrderWithItems extends SalesOrder {
  items: SalesOrderItem[]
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

export const salesService = {
  // Customers
  async listCustomers(params?: {
    page?: number
    page_size?: number
    search?: string
    status?: string
  }): Promise<PaginatedResponse<Customer>> {
    const response = await api.get('/customers', { params })
    return response.data
  },

  async getCustomer(id: string): Promise<Customer> {
    const response = await api.get(`/customers/${id}`)
    return response.data.data
  },

  async createCustomer(payload: Partial<Customer>): Promise<Customer> {
    const response = await api.post('/customers', payload)
    return response.data.data
  },

  async updateCustomer(id: string, payload: Partial<Customer>): Promise<Customer> {
    const response = await api.patch(`/customers/${id}`, payload)
    return response.data.data
  },

  async deactivateCustomer(id: string): Promise<void> {
    await api.delete(`/customers/${id}`)
  },

  // Sales Orders
  async listOrders(params?: {
    page?: number
    page_size?: number
    status?: string
    customer_id?: string
    warehouse_id?: string
  }): Promise<PaginatedResponse<SalesOrder>> {
    const response = await api.get('/sales-orders', { params })
    return response.data
  },

  async getOrder(id: string): Promise<SalesOrderWithItems> {
    const response = await api.get(`/sales-orders/${id}`)
    return response.data.data
  },

  async createOrder(payload: {
    customer_id?: string
    warehouse_id: string
    items: Array<{
      product_id: string
      unit_id: string
      quantity: number
      unit_price: number
    }>
    discount?: number
    tax?: number
    notes?: string
  }): Promise<SalesOrderWithItems> {
    const response = await api.post('/sales-orders', payload)
    return response.data.data
  },

  async updateOrder(id: string, payload: Partial<SalesOrder>): Promise<SalesOrderWithItems> {
    const response = await api.patch(`/sales-orders/${id}`, payload)
    return response.data.data
  },

  async confirmOrder(id: string): Promise<SalesOrder> {
    const response = await api.post(`/sales-orders/${id}/confirm`)
    return response.data.data
  },

  async completeOrder(id: string): Promise<SalesOrderWithItems> {
    const response = await api.post(`/sales-orders/${id}/complete`)
    return response.data.data
  },

  async cancelOrder(id: string): Promise<void> {
    await api.post(`/sales-orders/${id}/cancel`)
  },

  async getCustomerSales(customerId: string, params?: {
    page?: number
    page_size?: number
  }): Promise<PaginatedResponse<SalesOrder>> {
    const response = await api.get(`/customers/${customerId}/sales-orders`, { params })
    return response.data
  },
}
