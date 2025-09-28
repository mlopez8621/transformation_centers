'use client';

import { Tenant } from '@/lib/api';

interface TenantCardProps {
  tenant: Tenant;
}

export default function TenantCard({ tenant }: TenantCardProps) {
  return (
    <div className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      <div className="flex items-center space-x-4">
        {tenant.logo && (
          <img
            src={tenant.logo}
            alt={`${tenant.name} logo`}
            className="w-16 h-16 rounded-full object-cover"
          />
        )}
        <div className="flex-1">
          <h3 className="text-xl font-semibold text-gray-900">{tenant.name}</h3>
          <p className="text-gray-600 mt-1">{tenant.description}</p>
          <div className="mt-2 text-sm text-gray-500">
            <p>📍 {tenant.address}, {tenant.city}</p>
            <p>📧 {tenant.email}</p>
            <p>📞 {tenant.phone}</p>
          </div>
        </div>
      </div>
      <div className="mt-4 flex justify-between items-center">
        <span className={`px-3 py-1 rounded-full text-sm ${
          tenant.is_active 
            ? 'bg-green-100 text-green-800' 
            : 'bg-red-100 text-red-800'
        }`}>
          {tenant.is_active ? 'Activo' : 'Inactivo'}
        </span>
        <button className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors">
          Ver Programas
        </button>
      </div>
    </div>
  );
}
