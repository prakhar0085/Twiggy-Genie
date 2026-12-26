import { useState } from 'react'

import DishArt from '../../components/DishArt.jsx'
import Icon from '../../components/Icon.jsx'
import { Button, Notice } from '../../components/ui.jsx'
import { STATUS_LABELS, isActive } from './status.js'

const STEPS = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']
const clock = (at) => new Date(at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })

// Every step of the delivery, with the time each one happened.
function Timeline({ order }) {
  const reached = STEPS.indexOf(order.status)
  const times = Object.fromEntries(order.history.map((e) => [e.status, clock(e.at)]))
  return (
    <ol className="mt-3">
      {STEPS.map((step, index) => {
        const done = index <= reached
        const now = index === reached && isActive(order)
        return (
          <li key={step} aria-current={now ? 'step' : undefined} className="relative flex items-center gap-3 pb-2.5 last:pb-0">
            {index < STEPS.length - 1 && (
              <span className={`absolute top-5 bottom-0 left-[9px] w-0.5 ${index < reached ? 'bg-brand-600' : 'bg-stone-200'}`} />
            )}
            <span className={`relative grid h-5 w-5 shrink-0 place-items-center rounded-md border-2 ${done ? 'border-brand-600 bg-brand-600 text-white' : 'border-stone-200 bg-white'}`}>
              {now && <span className="absolute inset-0 animate-ping rounded-sm bg-brand-500 opacity-40" />}
              {done && <Icon name="check" className="h-3 w-3" />}
            </span>
            <span className={`flex-1 text-sm ${now ? 'font-semibold' : done ? 'text-stone-700' : 'text-stone-400'}`}>
              {STATUS_LABELS[step]}
            </span>
            <span className="text-xs text-stone-400 tabular-nums">{times[step]}</span>
          </li>
        )
      })}
    </ol>
  )
}

function OrderCard({ order, busy, onCancel, onReorder }) {
  const [open, setOpen] = useState(null) // null: follow whether the order is in progress
  const [asking, setAsking] = useState(false)
  const active = isActive(order)
  const expanded = open ?? active
  const tone = active
    ? 'bg-brand-50 text-brand-700'
    : order.status === 'DELIVERED' ? 'bg-green-50 text-green-700' : 'bg-stone-100 text-stone-500'

  return (
    <li className="rise rounded-xl border border-stone-200 bg-white p-3 text-sm">
      <button type="button" onClick={() => setOpen(!expanded)} aria-expanded={expanded} className="w-full text-left">
        <span className="flex items-center justify-between gap-2">
          <span className={`rounded-md px-2 py-0.5 text-xs font-semibold ${tone}`}>{STATUS_LABELS[order.status]}</span>
          <span className="text-xs text-stone-400">#{order.order_id.slice(0, 8)} · {clock(order.placed_at)}</span>
        </span>
        <span className="mt-2.5 flex items-center gap-2.5">
          <DishArt name={order.items[0]?.name ?? ''} />
          <span className="min-w-0 flex-1">
            <span className="flex justify-between gap-3 font-semibold">
              <span className="truncate">{order.restaurant.name}</span>
              <span className="tabular-nums">₹{order.total}</span>
            </span>
            <span className="block truncate text-xs text-stone-500">
              {order.items.map((i) => `${i.quantity} × ${i.name}`).join(', ')}
            </span>
          </span>
        </span>
      </button>
      {active && (
        <p className="mt-3 flex items-baseline gap-1.5">
          <span className="text-2xl font-semibold tracking-tight tabular-nums">{order.eta_minutes}</span>
          <span className="text-stone-500">minutes to go</span>
        </p>
      )}
      {expanded && order.status !== 'CANCELLED' && <Timeline order={order} />}
      <div className="mt-3 flex items-center gap-2">
        {!active && (
          <Button type="button" variant="secondary" disabled={busy} onClick={() => onReorder(order)}>
            Order again
          </Button>
        )}
        {order.can_cancel && !asking && (
          <Button type="button" variant="secondary" onClick={() => setAsking(true)}>Cancel order</Button>
        )}
        {order.can_cancel && asking && (
          <span className="flex flex-wrap items-center gap-2">
            <span className="text-stone-600">Cancel this order?</span>
            <Button type="button" onClick={() => onCancel(order.order_id)}>Yes, cancel</Button>
            <Button type="button" variant="secondary" onClick={() => setAsking(false)}>Keep it</Button>
          </span>
        )}
      </div>
    </li>
  )
}

export default function OrdersPanel({ orders, error, busy, onCancel, onReorder }) {
  return (
    <div className="h-full overflow-y-auto p-3">
      <Notice>{error}</Notice>
      {!orders.length ? (
        <p className="pt-10 text-center text-sm text-stone-500">No orders yet. They will appear here, live.</p>
      ) : (
        <ul className="space-y-3">
          {orders.map((order) => (
            <OrderCard key={order.order_id} order={order} busy={busy} onCancel={onCancel} onReorder={onReorder} />
          ))}
        </ul>
      )}
    </div>
  )
}
