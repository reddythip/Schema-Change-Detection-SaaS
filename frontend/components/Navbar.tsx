'use client'
import { Bell, LogOut, User } from 'lucide-react'
import { useAuthStore, useAlertStore } from '@/lib/store'
import { api } from '@/lib/api'
import { useRouter } from 'next/navigation'
import toast from 'react-hot-toast'

export default function Navbar() {
  const { user, logout } = useAuthStore()
  const { unreadCount } = useAlertStore()
  const router = useRouter()

  const handleLogout = async () => {
    try { await api.post('/auth/logout') } catch {}
    logout()
    router.push('/login')
    toast.success('Logged out')
  }

  return (
    <header className="flex items-center justify-between px-6 py-3 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 shadow-sm">
      <div />
      <div className="flex items-center gap-4">
        <a href="/alerts" className="relative text-gray-500 hover:text-indigo-600">
          <Bell size={20} />
          {unreadCount > 0 && (
            <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-4 h-4 flex items-center justify-center leading-none">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          )}
        </a>
        <span className="flex items-center gap-1 text-sm text-gray-600 dark:text-gray-300">
          <User size={16} />
          {user?.email ?? 'User'}
        </span>
        <button onClick={handleLogout} className="flex items-center gap-1 text-sm text-gray-500 hover:text-red-500">
          <LogOut size={16} /> Logout
        </button>
      </div>
    </header>
  )
}
