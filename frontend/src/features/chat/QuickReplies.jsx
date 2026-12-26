// The likely next messages, so common changes are one tap.
function options(hasCart, hasOrders, lastReply, ideas) {
  if (lastReply?.preview) return ['Make it two', 'Something less spicy', 'Add a dessert']
  if (hasCart) return ['Show my order preview', 'Add a dessert', 'Make it two']
  if (hasOrders) return ['My usual', 'Where is my order?', 'Something spicy under ₹300']
  if (ideas.length) return ideas.slice(0, 3).map((idea) => `Get me ${idea.dish.toLowerCase()}`)
  return ['Something spicy under ₹300', 'A light lunch', 'A dessert under ₹150']
}

export default function QuickReplies({ hasCart, hasOrders, lastReply, ideas, disabled, onPick }) {
  return (
    <ul aria-label="Quick replies" className="flex gap-2 overflow-x-auto pb-2 [scrollbar-width:none]">
      {options(hasCart, hasOrders, lastReply, ideas).map((text) => (
        <li key={text} className="shrink-0">
          <button type="button" disabled={disabled} onClick={() => onPick(text)}
            className="rounded-md border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium text-stone-700 transition-colors hover:border-brand-500 hover:text-brand-700 disabled:opacity-40">
            {text}
          </button>
        </li>
      ))}
    </ul>
  )
}
