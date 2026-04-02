'use client'
import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import LoadingSpinner from '@/components/LoadingSpinner'
import AlertCenter from '@/components/AlertCenter'
import { useAlertStore } from '@/lib/store'

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const { setUnreadCount } = useAlertStore()

  const load = () => {
    api.get('/alerts')
      .then(r => {
        setAlerts(r.data.items ?? [])
        setUnreadCount(r.data.unread_count ?? 0)
      })
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Alerts</h1>
      <AlertCenter alerts={alerts} onRefresh={load} />
    </div>
  )
}
