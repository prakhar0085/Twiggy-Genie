import { useState } from 'react'

import Icon from '../../components/Icon.jsx'
import { TOOL_LABELS } from './labels.js'

function Marker({ status }) {
  if (status === 'running') {
    return <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-stone-300 border-t-brand-600" />
  }
  const failed = status === 'error'
  return (
    <span className={`grid h-3.5 w-3.5 place-items-center rounded-md text-white ${failed ? 'bg-red-600' : 'bg-green-600'}`}>
      <Icon name={failed ? 'cross' : 'check'} className="h-2.5 w-2.5" />
    </span>
  )
}

// The steps Genie took, as a short timeline. Each opens to show what was sent.
export default function ToolTrace({ tools, latest }) {
  const [chosen, setChosen] = useState(null) // the user's own choice wins
  if (!tools.length) return null
  const open = chosen ?? latest
  const seconds = tools.reduce((sum, tool) => sum + (tool.ms ?? 0), 0) / 1000
  if (!open) {
    return (
      <button type="button" onClick={() => setChosen(true)} aria-expanded="false"
        className="mb-2 flex items-center gap-2 rounded-md border border-stone-200 bg-white px-3 py-1 text-xs text-stone-500 hover:border-stone-400 hover:text-ink">
        <Icon name="check" className="h-3 w-3 text-green-600" />
        {tools.length} {tools.length === 1 ? 'step' : 'steps'} · {seconds.toFixed(1)}s
      </button>
    )
  }
  return (
    <ol aria-label="Tool calls" className="mb-3">
      {tools.map((tool, index) => (
        <li key={tool.id} className="rise relative pl-6 text-[13px]">
          {index < tools.length - 1 && <span className="absolute top-5 bottom-0 left-[6.5px] w-px bg-stone-200" />}
          <span className="absolute top-[7px] left-0">
            <Marker status={tool.status} />
          </span>
          <details className="group py-1">
            <summary className="flex list-none items-baseline gap-2">
              <span className="shrink-0 font-medium text-stone-700 group-hover:text-ink">
                {TOOL_LABELS[tool.name] ?? tool.name}
              </span>
              <span className={`min-w-0 truncate ${tool.status === 'error' ? 'text-red-700' : 'text-stone-500'}`}>
                {tool.summary}
              </span>
              {tool.ms !== undefined && (
                <span className="ml-auto shrink-0 text-xs text-stone-400 tabular-nums">
                  {(tool.ms / 1000).toFixed(1)}s
                </span>
              )}
            </summary>
            <pre className="mt-1 overflow-x-auto rounded-md bg-stone-100 p-2 text-[11px] text-stone-600">
              {tool.name}({JSON.stringify(tool.args)})
            </pre>
          </details>
        </li>
      ))}
    </ol>
  )
}
