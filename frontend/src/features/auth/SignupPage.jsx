import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'

import { useAuth } from '../../app/auth.jsx'
import { Button, Field, Notice, PasswordInput, inputClass } from '../../components/ui.jsx'
import ProfileFields from '../profile/ProfileFields.jsx'
import { emptyProfile, toProfile } from '../profile/profile.js'
import AuthShell from './AuthShell.jsx'

const STEPS = ['Account', 'Food preferences']

function Stepper({ step }) {
  return (
    <ol aria-label="Sign up progress" className="mb-3 grid grid-cols-2 gap-2">
      {STEPS.map((name, index) => (
        <li key={name} aria-current={index === step ? 'step' : undefined}>
          <span className={`block h-1.5 rounded-sm transition-colors duration-500 ${index <= step ? 'bg-brand-600' : 'bg-stone-200'}`} />
          <span className={`mt-1.5 block text-xs font-medium ${index === step ? 'text-ink' : 'text-stone-400'}`}>
            {index + 1}. {name}
          </span>
        </li>
      ))}
    </ol>
  )
}

export default function SignupPage() {
  const { user, signup } = useAuth()
  const [step, setStep] = useState(0)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [form, setForm] = useState(emptyProfile)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) return <Navigate to="/" replace />

  async function submit(event) {
    event.preventDefault() // the browser has already checked this step's fields
    if (step === 0) {
      setStep(1)
      return
    }
    setBusy(true)
    setError('')
    try {
      await signup(email, password, toProfile(form))
    } catch (problem) {
      setError(problem.message)
      setBusy(false)
    }
  }

  const long = password.length >= 8

  return (
    <AuthShell title="Create your account"
      subtitle={step === 0 ? 'Two quick steps, then you can order.' : 'Genie applies these to every search.'}
      footer={<>Have an account? <Link to="/login" className="font-semibold text-brand-700 hover:underline">Log in</Link></>}>
      <Stepper step={step} />
      <form onSubmit={submit} className="space-y-3">
        {step === 0 ? (
          <div key="account" className="rise space-y-3">
            <Field label="Email">
              <input className={inputClass} type="email" autoComplete="email" required autoFocus
                placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
            </Field>
            <Field label="Password">
              <PasswordInput autoComplete="new-password" required minLength={8} placeholder="Choose a password"
                value={password} onChange={(e) => setPassword(e.target.value)} />
            </Field>
            <p className={`text-xs ${long ? 'text-green-700' : 'text-stone-500'}`}>
              {long ? '✓ Long enough' : `At least 8 characters (${password.length}/8)`}
            </p>
            <Button type="submit" className="w-full">Continue</Button>
          </div>
        ) : (
          <div key="food" className="rise space-y-2">
            <ProfileFields form={form} onChange={setForm} compact />
            <Notice>{error}</Notice>
            <div className="flex gap-2">
              <Button type="button" variant="secondary" onClick={() => setStep(0)} disabled={busy}>
                Back
              </Button>
              <Button type="submit" className="flex-1" disabled={busy}>
                {busy ? 'Creating…' : 'Create account'}
              </Button>
            </div>
          </div>
        )}
      </form>
    </AuthShell>
  )
}
