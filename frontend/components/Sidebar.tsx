'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import {
  Database, Table2, GitCompare, Bell, LayoutDashboard, ChevronLeft, ChevronRight,
} from 'lucide-react'
import { useUIStore } from '@/lib/store'

const nav = [
  { href: '/', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/datasources', label: 'Data Sources', icon: Database },
  { href: '/tables', label: 'Tables', icon: Table2 },
  { href: '/changes', label: 'Changes', icon: GitCompare },
  { href: '/alerts', label: 'Alerts', icon: Bell },
]

export default function Sidebar() {
  const pathname = usePathname()
  const { sidebarOpen, toggleSidebar } = useUIStore()

  return (
    <aside
      className={`flex flex-col bg-gray-900 text-gray-100 transition-all duration-200 ${
        sidebarOpen ? 'w-56' : 'w-14'
      }`}
    >
      <div className="flex items-center justify-between px-3 py-4 border-b border-gray-700">
        {sidebarOpen && <span className="font-bold text-lg tracking-tight">SchemaWatch</span>}
        <button onClick={toggleSidebar} className="text-gray-400 hover:text-white ml-auto">
          {sidebarOpen ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
        </button>
      </div>
      <nav className="flex-1 py-4 space-y-1">
        {nav.map(({ href, label, icon: Icon }) => {
          const active = href === '/'
            ? pathname === '/'
            : pathname === href || pathname.startsWith(`${href}/`)
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg mx-2 text-sm font-medium transition-colors ${
                active
                  ? 'bg-indigo-600 text-white'
                  : 'text-gray-300 hover:bg-gray-800 hover:text-white'
              }`}
            >
              <Icon size={18} className="shrink-0" />
              {sidebarOpen && <span>{label}</span>}
            </Link>
          )
        })}
      </nav>
    </aside>
  )
}
