import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { useAuth } from '../../app/auth.jsx'
import { Button, Field, Notice, PasswordInput, inputClass } from '../../components/ui.jsx'
import AuthShell from './AuthShell.jsx'

// Public demo accounts, created by the seed script (backend/scripts/demo_accounts.py).
const DEMO_PASSWORD = 'GenieDemo2026'
const DEMOS = [
  { label: 'Veg', email: 'demo-veg@example.com', about: 'Bengaluru, no peanut' },
  { label: 'Jain', email: 'demo-jain@example.com', about: 'Delhi, no gluten' },
  { label: 'Non-veg', email: 'demo-nonveg@example.com', about: 'Mumbai, no shellfish' },
]

export default function LoginPage() {
  const { user, login } = useAuth()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) return <Navigate to={location.state?.from ?? '/'} replace />

  async function signIn(withEmail, withPassword) {
    setBusy(true)
    setError('')
    try {
      await login(withEmail, withPassword)
    } catch (problem) {
      setError(problem.message)
      setBusy(false)
    }
  }

  function submit(event) {
    event.preventDefault()
    signIn(email, password)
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
      <fieldset className="mt-4" disabled={busy}>
        <legend className="mb-1.5 text-xs text-stone-500">Or try a demo account</legend>
        <div className="grid grid-cols-3 gap-2">
          {DEMOS.map((demo) => (
            <button key={demo.email} type="button" title={demo.about}
              onClick={() => signIn(demo.email, DEMO_PASSWORD)}
              className="rounded-lg border border-stone-300 px-2 py-1.5 text-xs font-semibold transition-colors hover:border-brand-500 hover:text-brand-700 disabled:opacity-40">
              {demo.label}
            </button>
          ))}
        </div>
      </fieldset>
    </AuthShell>
  )
}
