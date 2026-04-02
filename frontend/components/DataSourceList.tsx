'use client'
import { useState } from 'react'
import { api } from '@/lib/api'
import Modal from '@/components/Modal'
import toast from 'react-hot-toast'
import { Plus, Trash2, RefreshCw, TestTube2 } from 'lucide-react'

interface DataSourceListProps {
  sources: any[]
  onRefresh: () => void
}

const EMPTY_FORM = { name: '', type: 'sqlite', connection_string: '' }

export default function DataSourceList({ sources, onRefresh }: DataSourceListProps) {
  const [addOpen, setAddOpen] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.post('/datasources', form)
      toast.success('Data source added')
      setAddOpen(false)
      setForm(EMPTY_FORM)
      onRefresh()
    } catch (err: any) {
      toast.error(err.response?.data?.detail ?? 'Failed to save')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this data source?')) return
    try {
      await api.delete(`/datasources/${id}`)
      toast.success('Deleted')
      onRefresh()
    } catch {
      toast.error('Failed to delete')
    }
  }

  const handleTest = async (id: string) => {
    try {
      const { data } = await api.post(`/datasources/${id}/test`)
      toast.success(data.message ?? 'Connection OK')
    } catch {
      toast.error('Connection failed')
    }
  }

  const statusColor: Record<string, string> = {
    connected: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
    testing: 'bg-yellow-100 text-yellow-700',
    unknown: 'bg-gray-100 text-gray-600',
  }

  return (
    <>
      <div className="flex justify-end mb-3">
        <button
          onClick={() => setAddOpen(true)}
          className="flex items-center gap-1 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-indigo-700"
        >
          <Plus size={16} /> Add Source
        </button>
      </div>

      {sources.length === 0 ? (
        <p className="text-gray-500">No data sources yet. Add one above.</p>
      ) : (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow divide-y">
          {sources.map((s) => (
            <div key={s.id} className="flex items-center justify-between px-5 py-3">
              <div>
                <p className="font-medium">{s.name}</p>
                <p className="text-xs text-gray-500">{s.type}</p>
              </div>
              <div className="flex items-center gap-3">
                <span className={`text-xs px-2 py-0.5 rounded-full ${statusColor[s.connection_status] ?? statusColor.unknown}`}>
                  {s.connection_status ?? 'unknown'}
                </span>
                <button onClick={() => handleTest(s.id)} className="text-gray-400 hover:text-indigo-600">
                  <TestTube2 size={16} />
                </button>
                <button onClick={onRefresh} className="text-gray-400 hover:text-indigo-600">
                  <RefreshCw size={16} />
                </button>
                <button onClick={() => handleDelete(s.id)} className="text-gray-400 hover:text-red-500">
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal title="Add Data Source" open={addOpen} onClose={() => setAddOpen(false)}>
        <form onSubmit={handleSave} className="space-y-3">
          <input
            required
            placeholder="Name"
            value={form.name}
            onChange={e => setForm({ ...form, name: e.target.value })}
            className="w-full border rounded-lg px-3 py-2 text-sm"
          />
          <select
            value={form.type}
            onChange={e => setForm({ ...form, type: e.target.value })}
            className="w-full border rounded-lg px-3 py-2 text-sm"
          >
            <option value="sqlite">SQLite</option>
            <option value="postgres">PostgreSQL</option>
            <option value="snowflake">Snowflake</option>
          </select>
          <input
            required
            placeholder="Connection string"
            value={form.connection_string}
            onChange={e => setForm({ ...form, connection_string: e.target.value })}
            className="w-full border rounded-lg px-3 py-2 text-sm font-mono"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAddOpen(false)} className="px-4 py-2 rounded-lg text-sm border hover:bg-gray-50">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="px-4 py-2 rounded-lg text-sm bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-60">
              {saving ? 'Saving…' : 'Save'}
            </button>
          </div>
        </form>
      </Modal>
    </>
  )
}
