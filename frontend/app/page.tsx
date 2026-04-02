import Link from 'next/link'

export default function Home() {
  return (
    <main className="flex flex-col items-center justify-center min-h-screen gap-8 px-4">
      <h1 className="text-4xl font-bold text-brand-500">Schema Change Detection</h1>
      <p className="text-lg text-center text-gray-600 max-w-xl">
        Monitor your databases for schema drift. Get instant alerts when columns are added,
        removed, or modified.
      </p>
      <div className="flex gap-4">
        <Link href="/login" className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition">
          Login
        </Link>
        <Link href="/register" className="px-6 py-3 border border-blue-600 text-blue-600 rounded-lg hover:bg-blue-50 transition">
          Register
        </Link>
      </div>
    </main>
  )
}
