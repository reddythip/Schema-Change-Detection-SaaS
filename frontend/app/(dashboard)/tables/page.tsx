'use client'
import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import LoadingSpinner from '@/components/LoadingSpinner'
import TableList from '@/components/TableList'

export default function TablesPage() {
  const [tables, setTables] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  const load = () => {
    api.get('/tables').then(r => setTables(r.data.items)).finally(() => setLoading(false))
  }

  useEffect(load, [])

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Monitored Tables</h1>
      <TableList tables={tables} onRefresh={load} />
    </div>
  )
}
