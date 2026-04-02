import AuthForm from '@/components/AuthForm'
import Link from 'next/link'

export default function RegisterPage() {
  return (
    <div className="flex flex-col items-center justify-center min-h-screen gap-6">
      <h1 className="text-3xl font-bold">Create Account</h1>
      <AuthForm mode="register" />
      <p className="text-sm text-gray-500">
        Already have an account? <Link href="/login" className="text-blue-600 hover:underline">Login</Link>
      </p>
    </div>
  )
}
