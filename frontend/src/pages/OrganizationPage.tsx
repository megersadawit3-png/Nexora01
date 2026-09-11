import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Building2, GitBranch, Users as UsersIcon, Plus } from 'lucide-react'

import MainLayout from '../components/MainLayout'
import { organizationService, Branch, Department } from '../services/organization.service'

export default function OrganizationPage() {
  const [tab, setTab] = useState<'branches' | 'departments'>('branches')

  const { data: structure, isLoading } = useQuery({
    queryKey: ['organization-structure'],
    queryFn: () => organizationService.getStructure(),
  })

  const branches = structure?.branches ?? []
  const departments = structure?.departments ?? []
  const organization = structure?.organization

  return (
    <MainLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Organization</h1>
          <p className="text-sm text-gray-500 mt-1">
            {organization?.name || 'Manage branches and departments'}
          </p>
        </div>
        <button className="inline-flex items-center gap-2 px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition">
          <Plus size={18} />
          {tab === 'branches' ? 'Add Branch' : 'Add Department'}
        </button>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <div className="bg-white rounded-xl shadow-sm p-5">
          <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center mb-3">
            <Building2 className="text-blue-600" size={20} />
          </div>
          <p className="text-sm text-gray-500">Organization</p>
          <p className="text-lg font-bold text-gray-900 mt-1">
            {organization?.name || '—'}
          </p>
          <p className="text-xs text-gray-400 mt-1">
            {organization?.code || ''}
          </p>
        </div>
        <div className="bg-white rounded-xl shadow-sm p-5">
          <div className="w-10 h-10 rounded-lg bg-green-50 flex items-center justify-center mb-3">
            <GitBranch className="text-green-600" size={20} />
          </div>
          <p className="text-sm text-gray-500">Branches</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">
            {branches.length}
          </p>
        </div>
        <div className="bg-white rounded-xl shadow-sm p-5">
          <div className="w-10 h-10 rounded-lg bg-purple-50 flex items-center justify-center mb-3">
            <UsersIcon className="text-purple-600" size={20} />
          </div>
          <p className="text-sm text-gray-500">Departments</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">
            {departments.length}
          </p>
        </div>
      </div>

      {/* Tabs */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <div className="border-b border-gray-200 flex">
          <button
            onClick={() => setTab('branches')}
            className={`px-6 py-3 text-sm font-medium border-b-2 transition ${
              tab === 'branches'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            Branches
          </button>
          <button
            onClick={() => setTab('departments')}
            className={`px-6 py-3 text-sm font-medium border-b-2 transition ${
              tab === 'departments'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            Departments
          </button>
        </div>

        {isLoading ? (
          <div className="p-12 text-center text-gray-500">Loading...</div>
        ) : tab === 'branches' ? (
          branches.length === 0 ? (
            <div className="p-12 text-center">
              <p className="text-gray-500">No branches found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50 border-b border-gray-200">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                      Code
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                      Name
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                      Phone
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                      Status
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {branches.map((branch: Branch) => (
                    <tr key={branch.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 text-sm font-mono text-gray-700">
                        {branch.code}
                      </td>
                      <td className="px-6 py-4 text-sm font-medium text-gray-900">
                        {branch.name}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-600">
                        {branch.phone || '—'}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={`inline-flex px-2.5 py-0.5 rounded-full text-xs font-medium ${
                            branch.status === 'active'
                              ? 'bg-green-100 text-green-800'
                              : 'bg-gray-100 text-gray-800'
                          }`}
                        >
                          {branch.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : departments.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-gray-500">No departments found</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Code
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Name
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Description
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {departments.map((dept: Department) => (
                  <tr key={dept.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 text-sm font-mono text-gray-700">
                      {dept.code}
                    </td>
                    <td className="px-6 py-4 text-sm font-medium text-gray-900">
                      {dept.name}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {dept.description || '—'}
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={`inline-flex px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          dept.status === 'active'
                            ? 'bg-green-100 text-green-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}
                      >
                        {dept.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </MainLayout>
  )
}
