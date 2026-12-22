import { useEffect, useState } from 'react'

import { getHealth } from '../api/client.js'

export default function App() {
  const [status, setStatus] = useState('checking...')

  useEffect(() => {
    getHealth()
      .then((health) => setStatus(health.status))
      .catch(() => setStatus('unreachable'))
  }, [])

  return (
    <main className="mx-auto max-w-xl p-8">
      <h1 className="text-3xl font-bold">Twiggy Genie</h1>
      <p className="mt-2 text-gray-600">Order food by asking for it.</p>
      <p className="mt-6">Backend: {status}</p>
    </main>
  )
}
