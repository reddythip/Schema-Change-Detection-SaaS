'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import toast from 'react-hot-toast'
import { api } from '@/lib/api'
import { useAuthStore } from '@/lib/store'

interface Props { mode: 'login' | 'register' }

export default function AuthForm({ mode }: Props) {
  const router = useRouter()
  const setAuth = useAuthStore((s) => s.setAuth)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      if (mode === 'register') {
        await api.post('/auth/register', { email, password })
        toast.success('Account created! Please login.')
        router.push('/login')
      } else {
        const { data } = await api.post('/auth/login', { email, password })
        setAuth(data.user, data.access_token, data.refresh_token)
        toast.success('Welcome back!')
        router.push('/datasources')
      }
    } catch (err: any) {
      if (!err?.response) {
        toast.error('Cannot reach backend API. Check that it is running on port 8000 and CORS is configured.')
      } else {
        toast.error(err?.response?.data?.error?.message || err?.response?.data?.detail || 'Something went wrong')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4 w-full max-w-sm">
      <input
        type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
        placeholder="Email" className="border rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <input
        type="password" required value={password} onChange={(e) => setPassword(e.target.value)}
        placeholder="Password" className="border rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <button type="submit" disabled={loading}
        className="bg-blue-600 text-white py-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition">
        {loading ? 'Please wait…' : mode === 'login' ? 'Login' : 'Register'}
      </button>
    </form>
  )
}
