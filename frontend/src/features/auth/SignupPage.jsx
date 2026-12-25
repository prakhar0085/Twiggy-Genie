import { useState } from 'react'
import { Navigate } from 'react-router-dom'

import { useAuth } from '../../app/auth.jsx'
import { Button, Card, Field, Notice, inputClass } from '../../components/ui.jsx'
import ProfileFields from '../profile/ProfileFields.jsx'
import { emptyProfile, toProfile } from '../profile/profile.js'

export default function SignupPage() {
  const { user, signup } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [form, setForm] = useState(emptyProfile)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) return <Navigate to="/" replace />

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await signup(email, password, toProfile(form))
    } catch (problem) {
      setError(problem.message)
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <Card title="Create your account">
        <form onSubmit={submit} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Email">
              <input className={inputClass} type="email" autoComplete="email" required value={email}
                onChange={(e) => setEmail(e.target.value)} />
            </Field>
            <Field label="Password" hint="At least 8 characters.">
              <input className={inputClass} type="password" autoComplete="new-password" required
                minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
            </Field>
          </div>
          <ProfileFields form={form} onChange={setForm} />
          <Notice>{error}</Notice>
          <Button type="submit" disabled={busy}>{busy ? 'Creating...' : 'Sign up'}</Button>
        </form>
      </Card>
    </div>
  )
}
