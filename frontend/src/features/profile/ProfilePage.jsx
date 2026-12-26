import { useState } from 'react'

import { saveProfile } from '../../api/account.js'
import { useAuth } from '../../app/auth.jsx'
import { Button, Card, Notice } from '../../components/ui.jsx'
import McpToken from './McpToken.jsx'
import ProfileFields from './ProfileFields.jsx'
import { toForm, toProfile } from './profile.js'

export default function ProfilePage() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState(() => toForm(user.profile))
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState('')
  const [error, setError] = useState('')

  function change(next) {
    setSaved('')
    setForm(next)
  }

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const updated = await saveProfile(toProfile(form))
      setUser(updated)
      setForm(toForm(updated.profile)) // show how allergies were understood
      setSaved('Profile saved.')
    } catch (problem) {
      setError(problem.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Card title="Your profile">
        <p className="mb-4 text-sm text-stone-500">{user.email}</p>
        <form onSubmit={submit} className="space-y-4">
          <ProfileFields form={form} onChange={change} />
          <Notice>{error}</Notice>
          <Notice tone="success">{saved}</Notice>
          <Button type="submit" disabled={saving}>{saving ? 'Saving...' : 'Save'}</Button>
        </form>
      </Card>
      <McpToken />
    </div>
  )
}
