import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { useAuth } from '../../app/auth.jsx'
import { Button, Card, Field, Notice, inputClass } from '../../components/ui.jsx'

export default function LoginPage() {
  const { user, login } = useAuth()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) return <Navigate to={location.state?.from ?? '/'} replace />

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(email, password)
    } catch (problem) {
      setError(problem.message)
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <Card title="Log in">
        <form onSubmit={submit} className="space-y-4">
          <Field label="Email">
            <input className={inputClass} type="email" autoComplete="email" required value={email}
              onChange={(e) => setEmail(e.target.value)} />
          </Field>
          <Field label="Password">
            <input className={inputClass} type="password" autoComplete="current-password" required
              value={password} onChange={(e) => setPassword(e.target.value)} />
          </Field>
          <Notice>{error}</Notice>
          <Button type="submit" disabled={busy}>{busy ? 'Logging in...' : 'Log in'}</Button>
        </form>
        <p className="mt-4 text-sm text-gray-600">
          New here? <Link to="/signup" className="text-orange-700 underline">Create an account</Link>
        </p>
      </Card>
    </div>
  )
}
