'use client'
import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import LoadingSpinner from '@/components/LoadingSpinner'
import ChangeLog from '@/components/ChangeLog'

export default function ChangesPage() {
  const [changes, setChanges] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/changes?limit=50')
      .then(r => setChanges(r.data.items ?? r.data))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Schema Changes</h1>
      <ChangeLog changes={changes} />
    </div>
  )
}
