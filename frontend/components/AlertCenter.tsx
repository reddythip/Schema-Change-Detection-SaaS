'use client'
import { api } from '@/lib/api'
import { useAlertStore } from '@/lib/store'
import toast from 'react-hot-toast'
import { CheckCheck, Trash2 } from 'lucide-react'

interface AlertCenterProps {
  alerts: any[]
  onRefresh: () => void
}

const severityColors: Record<string, string> = {
  critical: 'border-l-red-500',
  high: 'border-l-orange-400',
  medium: 'border-l-yellow-400',
  low: 'border-l-green-400',
  info: 'border-l-blue-400',
}

export default function AlertCenter({ alerts, onRefresh }: AlertCenterProps) {
  const { clearUnread, decrementUnread } = useAlertStore()

  const markAllRead = async () => {
    await api.put('/alerts/mark-all-read')
    clearUnread()
    onRefresh()
  }

  const markRead = async (id: string, isRead: boolean) => {
    if (isRead) return
    await api.put(`/alerts/${id}`, { is_read: true })
    decrementUnread()
    onRefresh()
  }

  const deleteAlert = async (id: string) => {
    await api.delete(`/alerts/${id}`)
    toast.success('Alert deleted')
    onRefresh()
  }

  if (alerts.length === 0) return <p className="text-gray-500">No alerts.</p>

  return (
    <div>
      <div className="flex justify-end mb-3">
        <button
          onClick={markAllRead}
          className="flex items-center gap-1 text-sm text-indigo-600 hover:text-indigo-700"
        >
          <CheckCheck size={16} /> Mark all read
        </button>
      </div>
      <div className="space-y-2">
        {alerts.map((a) => (
          <div
            key={a.id}
            onClick={() => markRead(a.id, a.is_read)}
            className={`bg-white dark:bg-gray-800 rounded-xl shadow px-4 py-3 border-l-4 cursor-pointer transition-opacity ${
              severityColors[a.severity] ?? 'border-l-gray-300'
            } ${a.is_read ? 'opacity-60' : ''}`}
          >
            <div className="flex items-start justify-between">
              <div>
                <p className={`font-medium text-sm ${!a.is_read ? 'text-gray-900 dark:text-white' : 'text-gray-500'}`}>
                  {a.title}
                </p>
                <p className="text-xs text-gray-500 mt-0.5">{a.message}</p>
                <p className="text-xs text-gray-400 mt-1">
                  {a.sent_at ? new Date(a.sent_at).toLocaleString() : ''}
                </p>
              </div>
              <button
                onClick={(e) => { e.stopPropagation(); deleteAlert(a.id) }}
                className="text-gray-300 hover:text-red-500 ml-2"
              >
                <Trash2 size={15} />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
