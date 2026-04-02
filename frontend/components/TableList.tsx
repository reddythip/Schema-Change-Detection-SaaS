'use client'
import { useState } from 'react'
import { api } from '@/lib/api'
import Modal from '@/components/Modal'
import toast from 'react-hot-toast'
import { Plus, Trash2, Eye, RefreshCw } from 'lucide-react'
import Link from 'next/link'

interface TableListProps {
  tables: any[]
  onRefresh: () => void
}

const EMPTY_FORM = { table_name: '', schema_name: 'public', data_source_id: '', check_interval: 3600 }

export default function TableList({ tables, onRefresh }: TableListProps) {
  const [addOpen, setAddOpen] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [sources, setSources] = useState<any[]>([])
  const [saving, setSaving] = useState(false)
  const [checkingId, setCheckingId] = useState<string | null>(null)

  const openModal = async () => {
    const { data } = await api.get('/datasources')
    setSources(data.items ?? [])
    setAddOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.post('/tables', form)
      toast.success('Table added')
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
    if (!confirm('Remove this table from monitoring?')) return
    try {
      await api.delete(`/tables/${id}`)
      toast.success('Removed')
      onRefresh()
    } catch {
      toast.error('Failed to remove')
    }
  }

  const handleCheckNow = async (id: string) => {
    setCheckingId(id)
    try {
      await api.post(`/tables/${id}/check-now`)
      toast.success('Schema check completed')
      onRefresh()
    } catch (err: any) {
      toast.error(err.response?.data?.detail ?? 'Schema check failed')
    } finally {
      setCheckingId(null)
    }
  }

  return (
    <>
      <div className="flex justify-end mb-3">
        <button
          onClick={openModal}
          className="flex items-center gap-1 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-indigo-700"
        >
          <Plus size={16} /> Add Table
        </button>
      </div>

      {tables.length === 0 ? (
        <p className="text-gray-500">No tables monitored yet.</p>
      ) : (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow divide-y">
          {tables.map((t) => (
            <div key={t.id} className="flex items-center justify-between px-5 py-3">
              <div>
                <p className="font-medium font-mono">
                  {t.schema_name}.{t.table_name}
                </p>
                <p className="text-xs text-gray-500">
                  Every {Math.floor(t.check_interval / 60)}min{' '}
                  {t.last_checked_at
                    ? `· Last checked ${new Date(t.last_checked_at).toLocaleString()}`
                    : '· Never checked'}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={() => handleCheckNow(t.id)}
                  disabled={checkingId === t.id}
                  className="text-gray-400 hover:text-emerald-600 disabled:opacity-50"
                  title="Run schema check now"
                >
                  <RefreshCw size={16} className={checkingId === t.id ? 'animate-spin' : ''} />
                </button>
                <Link href={`/changes?table_id=${t.id}`} className="text-gray-400 hover:text-indigo-600">
                  <Eye size={16} />
                </Link>
                <button onClick={() => handleDelete(t.id)} className="text-gray-400 hover:text-red-500">
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal title="Add Table" open={addOpen} onClose={() => setAddOpen(false)}>
        <form onSubmit={handleSave} className="space-y-3">
          <select
            required
            value={form.data_source_id}
            onChange={e => setForm({ ...form, data_source_id: e.target.value })}
            className="w-full border rounded-lg px-3 py-2 text-sm"
          >
            <option value="">Select data source…</option>
            {sources.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <input
            required
            placeholder="Table name"
            value={form.table_name}
            onChange={e => setForm({ ...form, table_name: e.target.value })}
            className="w-full border rounded-lg px-3 py-2 text-sm font-mono"
          />
          <input
            placeholder="Schema name (default: public)"
            value={form.schema_name}
            onChange={e => setForm({ ...form, schema_name: e.target.value })}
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
