const LABELS = {
  search_restaurants: 'Searching restaurants',
  get_menu: 'Reading the menu',
  add_to_cart: 'Updating your cart',
  view_cart: 'Checking your cart',
  preview_order: 'Preparing the preview',
  place_order: 'Placing your order',
  track_order: 'Tracking your order',
  cancel_order: 'Cancelling your order',
}

const ICONS = {
  running: <span className="inline-block animate-spin text-orange-600">◌</span>,
  success: <span className="text-green-700">✓</span>,
  error: <span className="text-red-700">✕</span>,
}

export default function ToolTrace({ tools }) {
  if (!tools.length) return null
  return (
    <ol aria-label="Tool calls" className="mb-2 space-y-1 text-sm">
      {tools.map((tool) => (
        <li key={tool.id} className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-1.5">
          <details>
            <summary className="flex cursor-pointer items-center gap-2">
              {ICONS[tool.status]}
              <span className="font-medium">{LABELS[tool.name] ?? tool.name}</span>
              <span className={tool.status === 'error' ? 'text-red-700' : 'text-gray-600'}>
                {tool.summary}
              </span>
              {tool.ms !== undefined && <span className="ml-auto text-gray-400">{tool.ms} ms</span>}
            </summary>
            <pre className="mt-1 overflow-x-auto text-xs text-gray-600">
              {tool.name}({JSON.stringify(tool.args)})
            </pre>
          </details>
        </li>
      ))}
    </ol>
  )
}
