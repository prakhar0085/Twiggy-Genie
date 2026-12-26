import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { useAuth } from '../../app/auth.jsx'
import { Button, Field, Notice, PasswordInput, inputClass } from '../../components/ui.jsx'
import AuthShell from './AuthShell.jsx'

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
    <AuthShell title="Welcome back" subtitle="Log in and tell Genie what you feel like eating."
      footer={<>New here? <Link to="/signup" className="font-semibold text-brand-700 hover:underline">Create an account</Link></>}>
      <form onSubmit={submit} className="space-y-3">
        <Field label="Email">
          <input className={inputClass} type="email" autoComplete="email" required autoFocus
            placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Password">
          <PasswordInput autoComplete="current-password" required placeholder="Your password"
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <Notice>{error}</Notice>
        <Button type="submit" className="w-full" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</Button>
      </form>
    </AuthShell>
  )
}
