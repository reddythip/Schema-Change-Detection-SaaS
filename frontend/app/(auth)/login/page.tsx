import AuthForm from '@/components/AuthForm'
import Link from 'next/link'

export default function LoginPage() {
  return (
    <div className="flex flex-col items-center justify-center min-h-screen gap-6">
      <h1 className="text-3xl font-bold">Login</h1>
      <AuthForm mode="login" />
      <p className="text-sm text-gray-500">
        No account? <Link href="/register" className="text-blue-600 hover:underline">Register here</Link>
      </p>
    </div>
  )
}
