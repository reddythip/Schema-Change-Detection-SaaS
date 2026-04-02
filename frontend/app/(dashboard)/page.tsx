'use client'
import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import LoadingSpinner from '@/components/LoadingSpinner'

export default function DashboardPage() {
  const [changes, setChanges] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/changes/recent?hours=24&limit=10')
      .then(r => setChanges(r.data))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Dashboard</h1>
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-4">
        <h2 className="text-lg font-semibold mb-2">Recent Schema Changes (24h)</h2>
        {changes.length === 0 ? (
          <p className="text-gray-500">No recent changes.</p>
        ) : (
          <ul className="divide-y">
            {changes.map((c) => (
              <li key={c.id} className="py-2 flex items-center justify-between">
                <span className="font-medium">{c.column_name}</span>
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  c.impact_level === 'critical' ? 'bg-red-100 text-red-700' :
                  c.impact_level === 'high' ? 'bg-orange-100 text-orange-700' :
                  c.impact_level === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                  'bg-green-100 text-green-700'
                }`}>{c.impact_level}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
