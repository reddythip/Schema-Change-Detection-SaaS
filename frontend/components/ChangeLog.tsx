interface ChangeLogProps {
  changes: any[]
}

const impactColors: Record<string, string> = {
  critical: 'bg-red-100 text-red-700',
  high: 'bg-orange-100 text-orange-700',
  medium: 'bg-yellow-100 text-yellow-700',
  low: 'bg-green-100 text-green-700',
}

const changeTypeLabel: Record<string, string> = {
  column_added: 'Added',
  column_removed: 'Removed',
  type_changed: 'Type Changed',
  nullable_changed: 'Nullable Changed',
}

export default function ChangeLog({ changes }: ChangeLogProps) {
  if (changes.length === 0) {
    return <p className="text-gray-500">No schema changes found.</p>
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl shadow overflow-hidden">
      <table className="min-w-full text-sm">
        <thead className="bg-gray-50 dark:bg-gray-700 text-gray-600 dark:text-gray-300">
          <tr>
            <th className="px-4 py-3 text-left font-medium">Column</th>
            <th className="px-4 py-3 text-left font-medium">Change</th>
            <th className="px-4 py-3 text-left font-medium">Impact</th>
            <th className="px-4 py-3 text-left font-medium">Before</th>
            <th className="px-4 py-3 text-left font-medium">After</th>
            <th className="px-4 py-3 text-left font-medium">Detected</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {changes.map((c) => (
            <tr key={c.id} className="hover:bg-gray-50 dark:hover:bg-gray-700/40">
              <td className="px-4 py-3 font-mono">{c.column_name ?? '—'}</td>
              <td className="px-4 py-3">{changeTypeLabel[c.change_type] ?? c.change_type}</td>
              <td className="px-4 py-3">
                <span className={`px-2 py-0.5 rounded-full text-xs ${impactColors[c.impact_level] ?? ''}`}>
                  {c.impact_level}
                </span>
              </td>
              <td className="px-4 py-3 font-mono text-xs text-gray-500">{c.old_value ?? '—'}</td>
              <td className="px-4 py-3 font-mono text-xs text-gray-500">{c.new_value ?? '—'}</td>
              <td className="px-4 py-3 text-xs text-gray-400">
                {c.detected_at ? new Date(c.detected_at).toLocaleString() : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
