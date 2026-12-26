import { useEffect, useState } from 'react'

import { AFTER_TOOL, TOOL_LABELS } from './labels.js'

const SLOW_AFTER_SECONDS = 12

// A live line saying what is happening now, taken from the events received so far.
export default function Progress({ tools }) {
  const [seconds, setSeconds] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(timer)
  }, [])

  const running = tools.find((tool) => tool.status === 'running')
  const last = tools.at(-1)
  let label = 'Reading your request'
  if (running) label = TOOL_LABELS[running.name] ?? running.name
  else if (last) label = AFTER_TOOL[last.name] ?? 'Thinking'

  return (
    <div role="status" className="mt-2 flex items-center gap-2 text-sm text-stone-600">
      <span aria-hidden="true" className="flex gap-1">
        {[0, 150, 300].map((delay) => (
          <span key={delay} style={{ animationDelay: `${delay}ms` }}
            className="h-1.5 w-1.5 animate-bounce rounded-sm bg-brand-500" />
        ))}
      </span>
      <span className="animate-pulse font-medium">{label}…</span>
      {seconds >= 2 && <span className="text-stone-400">{seconds}s</span>}
      {seconds >= SLOW_AFTER_SECONDS && (
        <span className="text-stone-400">· the free model is busy, still trying</span>
      )}
    </div>
  )
}
