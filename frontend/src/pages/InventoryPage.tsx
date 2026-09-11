import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Warehouse as WarehouseIcon, Package, AlertTriangle, XCircle } from 'lucide-react'

import MainLayout from '../components/MainLayout'
import { inventoryService, Warehouse } from '../services/inventory.service'

export default function InventoryPage() {
  const [selectedWarehouse, setSelectedWarehouse] = useState<string>('')
  const [page, setPage] = useState(1)

  const { data: summary } = useQuery({
    queryKey: ['inventory-summary'],
    queryFn: () => inventoryService.getSummary(),
  })

  const { data: warehouses } = useQuery({
    queryKey: ['warehouses'],
    queryFn: () => inventoryService.listWarehouses({ status: 'active' }),
  })

  const { data: stockData, isLoading } = useQuery({
    queryKey: ['stock', page, selectedWarehouse],
    queryFn: () =>
      inventoryService.listStock({
        page,
        page_size: 25,
        warehouse_id: selectedWarehouse || undefined,
      }),
  })

  const balances = stockData?.data ?? []
  const meta = stockData?.meta

  return (
    <MainLayout>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Inventory</h1>
        <p className="text-sm text-gray-500 mt-1">
          Monitor stock levels across warehouses
        </p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <SummaryCard
          icon={<Package className="text-blue-600" size={24} />}
          label="Total Products"
          value={summary?.total_products ?? 0}
          bg="bg-blue-50"
        />
        <SummaryCard
          icon={<WarehouseIcon className="text-green-600" size={24} />}
          label="Warehouses"
          value={summary?.warehouse_count ?? 0}
          bg="bg-green-50"
        />
        <SummaryCard
          icon={<AlertTriangle className="text-yellow-600" size={24} />}
          label="Low Stock"
          value={summary?.low_stock_count ?? 0}
          bg="bg-yellow-50"
        />
        <SummaryCard
          icon={<XCircle className="text-red-600" size={24} />}
          label="Out of Stock"
          value={summary?.out_of_stock_count ?? 0}
          bg="bg-red-50"
        />
      </div>

      {/* Filter */}
      <div className="bg-white rounded-xl shadow-sm p-4 mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Filter by Warehouse
        </label>
        <select
          value={selectedWarehouse}
          onChange={(e) => {
            setSelectedWarehouse(e.target.value)
            setPage(1)
          }}
          className="w-full sm:w-64 px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
        >
          <option value="">All Warehouses</option>
          {warehouses?.map((w: Warehouse) => (
            <option key={w.id} value={w.id}>
              {w.name} ({w.code})
            </option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        {isLoading ? (
          <div className="p-12 text-center text-gray-500">Loading...</div>
        ) : balances.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-gray-500">No stock records found</p>
            <p className="text-sm text-gray-400 mt-1">
              Receive stock to see inventory here
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Warehouse ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Product ID
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                    Quantity
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                    Reserved
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Updated
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {balances.map((b) => (
                  <tr key={b.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 text-sm font-mono text-gray-600">
                      {b.warehouse_id.substring(0, 8)}...
                    </td>
                    <td className="px-6 py-4 text-sm font-mono text-gray-600">
                      {b.product_id.substring(0, 8)}...
                    </td>
                    <td className="px-6 py-4 text-sm font-semibold text-gray-900 text-right">
                      {b.quantity}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600 text-right">
                      {b.reserved_quantity}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">
                      {new Date(b.updated_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {meta && meta.total_pages > 1 && (
          <div className="px-6 py-4 border-t border-gray-200 flex items-center justify-between">
            <p className="text-sm text-gray-500">
              Page {meta.page} of {meta.total_pages} ({meta.total} items)
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={meta.page <= 1}
                className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg disabled:opacity-50 hover:bg-gray-50"
              >
                Previous
              </button>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={meta.page >= meta.total_pages}
                className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg disabled:opacity-50 hover:bg-gray-50"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </MainLayout>
  )
}

interface SummaryCardProps {
  icon: React.ReactNode
  label: string
  value: number
  bg: string
}

function SummaryCard({ icon, label, value, bg }: SummaryCardProps) {
  return (
    <div className="bg-white rounded-xl shadow-sm p-5">
      <div className={`w-10 h-10 rounded-lg ${bg} flex items-center justify-center mb-3`}>
        {icon}
      </div>
      <p className="text-sm text-gray-500">{label}</p>
      <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
    </div>
  )
}
