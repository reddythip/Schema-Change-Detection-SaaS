'use client'
import { useState } from 'react'
import { api } from '@/lib/api'
import { ChevronDown, ChevronRight } from 'lucide-react'

interface SchemaViewerProps {
  tableId: string
}

export default function SchemaViewer({ tableId }: SchemaViewerProps) {
  const [snapshots, setSnapshots] = useState<any[]>([])
  const [expanded, setExpanded] = useState(false)
  const [loading, setLoading] = useState(false)

  const toggle = async () => {
    if (!expanded && snapshots.length === 0) {
      setLoading(true)
      const { data } = await api.get(`/schema/${tableId}`)
      setSnapshots(data.items ?? [])
      setLoading(false)
    }
    setExpanded((v) => !v)
  }

  const latest = snapshots[0]

  return (
    <div className="border rounded-lg overflow-hidden text-sm">
      <button
        onClick={toggle}
        className="w-full flex items-center justify-between px-4 py-2 bg-gray-50 dark:bg-gray-700 hover:bg-gray-100"
      >
        <span className="font-medium">Schema History ({snapshots.length} snapshots)</span>
        {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
      </button>

      {expanded && (
        <div className="p-4">
          {loading ? (
            <p className="text-gray-400">Loading…</p>
          ) : !latest ? (
            <p className="text-gray-500">No snapshots captured yet.</p>
          ) : (
            <>
              <p className="text-xs text-gray-400 mb-2">
                Latest: {new Date(latest.captured_at).toLocaleString()} · {latest.column_count} columns
              </p>
              <table className="min-w-full">
                <thead>
                  <tr className="text-left text-xs text-gray-500">
                    <th className="pr-4 pb-1">Column</th>
                    <th className="pr-4 pb-1">Type</th>
                    <th className="pb-1">Nullable</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(latest.schema_json ?? {}).map(([col, info]: any) => (
                    <tr key={col} className="border-t">
                      <td className="pr-4 py-1 font-mono">{col}</td>
                      <td className="pr-4 py-1 text-gray-500">{info.data_type ?? info.type}</td>
                      <td className="py-1 text-gray-500">{info.is_nullable ?? info.nullable ? 'YES' : 'NO'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </div>
  )
}
