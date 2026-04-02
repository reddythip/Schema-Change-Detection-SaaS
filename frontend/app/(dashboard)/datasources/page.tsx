'use client'
import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import LoadingSpinner from '@/components/LoadingSpinner'
import DataSourceList from '@/components/DataSourceList'

export default function DataSourcesPage() {
  const [sources, setSources] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  const load = () => {
    api.get('/datasources').then(r => setSources(r.data.items)).finally(() => setLoading(false))
  }

  useEffect(load, [])

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Data Sources</h1>
      <DataSourceList sources={sources} onRefresh={load} />
    </div>
  )
}
