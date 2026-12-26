import { isActive } from '../orders/status.js'

function Tab({ id, label, count, live, tab, onSelect }) {
  const selected = tab === id
  return (
    <button type="button" role="tab" aria-selected={selected} onClick={() => onSelect(id)}
      className={`flex flex-1 items-center justify-center gap-2 border-b-2 text-sm font-semibold transition-colors ${selected ? 'border-brand-600 text-ink' : 'border-transparent text-stone-400 hover:text-stone-700'}`}>
      {label}
      {count > 0 && (
        <span key={count} className={`rise rounded-md px-1.5 text-xs ${selected ? 'bg-brand-600 text-white' : 'bg-stone-200 text-stone-600'}`}>
          {count}
        </span>
      )}
      {live && <span className="h-2 w-2 animate-pulse rounded-sm bg-brand-500" />}
    </button>
  )
}

export default function SidePanel({ tab, onSelect, cartCount, orders, cart, list }) {
  return (
    <div className="flex h-full flex-col overflow-hidden bg-white">
      <div role="tablist" className="flex h-12 shrink-0 border-b border-stone-200">
        <Tab id="cart" label="Cart" count={cartCount} tab={tab} onSelect={onSelect} />
        <Tab id="orders" label="Orders" count={orders.length} live={orders.some(isActive)} tab={tab} onSelect={onSelect} />
      </div>
      <div role="tabpanel" className="min-h-0 flex-1">{tab === 'cart' ? cart : list}</div>
    </div>
  )
}
