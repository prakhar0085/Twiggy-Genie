import { useState } from 'react'

import { createMcpToken, revokeMcpTokens } from '../../api/account.js'
import { Button, Card, Notice } from '../../components/ui.jsx'

export default function McpToken() {
  const [token, setToken] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  async function run(action) {
    setError('')
    setMessage('')
    setCopied(false)
    try {
      await action()
    } catch (problem) {
      setError(problem.message)
    }
  }

  const create = () => run(async () => setToken((await createMcpToken()).token))
  const copy = () =>
    run(async () => {
      await navigator.clipboard.writeText(token)
      setCopied(true)
    })
  const revoke = () =>
    run(async () => {
      await revokeMcpTokens()
      setToken('')
      setMessage('All assistant tokens are revoked.')
    })

  return (
    <Card title="Connect another assistant">
      <p className="mb-3 text-sm text-stone-600">
        Order from Claude, Cursor or any MCP client. Server address:{' '}
        <code className="rounded bg-stone-100 px-1">{window.location.origin}/mcp</code>
      </p>
      <div className="flex gap-2">
        <Button type="button" onClick={create}>Create token</Button>
        <Button type="button" variant="secondary" onClick={revoke}>Revoke all</Button>
      </div>
      {token && (
        <div className="mt-3">
          <p className="text-sm font-medium">Copy it now. It is not shown again.</p>
          <code className="mt-1 block break-all rounded bg-stone-100 p-2 text-sm">{token}</code>
          <Button type="button" variant="secondary" className="mt-2" onClick={copy}>
            {copied ? 'Copied' : 'Copy token'}
          </Button>
        </div>
      )}
      <div className="mt-3 space-y-2">
        <Notice tone="success">{message}</Notice>
        <Notice>{error}</Notice>
      </div>
    </Card>
  )
}
