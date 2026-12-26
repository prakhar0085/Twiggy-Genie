import DietMark from '../../components/DietMark.jsx'
import DishArt from '../../components/DishArt.jsx'
import Icon from '../../components/Icon.jsx'
import { Notice } from '../../components/ui.jsx'
import Checkout from './Checkout.jsx'

const step = 'grid h-7 w-7 place-items-center text-brand-700 transition-colors hover:bg-brand-50 disabled:opacity-30'

function BudgetBar({ total, budget }) {
  const over = total > budget
  return (
    <div className="mt-3">
      <div className="flex justify-between text-xs">
        <span className="text-stone-500">Usual budget ₹{budget}</span>
        <span className={over ? 'font-semibold text-amber-700' : 'text-green-700'}>
          {over ? `₹${total - budget} over` : `₹${budget - total} left`}
        </span>
      </div>
      <div className="mt-1 h-1.5 overflow-hidden rounded-sm bg-stone-100">
        <div style={{ width: `${Math.min(100, (total / budget) * 100)}%` }}
          className={`h-full rounded-md transition-all duration-500 ${over ? 'bg-amber-500' : 'bg-green-600'}`} />
      </div>
    </div>
  )
}

export default function CartPanel({ cart, budget, error, busy, onChange, onClear, onPlaced, onSuggest }) {
  const items = cart?.items ?? []
  if (!items.length) {
    return (
      <div className="flex h-full flex-col items-center justify-center p-6 text-center">
        <span className="grid h-14 w-14 place-items-center rounded-md bg-stone-100 text-stone-400">
          <Icon name="bag" className="h-6 w-6" />
        </span>
        <p className="mt-3 font-semibold">Your cart is empty</p>
        <p className="mt-1 text-sm text-stone-500">Ask Genie, or start with one of these.</p>
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          {['Show me dosas', 'A dessert under ₹150'].map((text) => (
            <button key={text} type="button" onClick={() => onSuggest(text)}
              className="rounded-md border border-stone-300 px-3 py-1.5 text-xs font-medium hover:border-brand-500 hover:text-brand-700">
              {text}
            </button>
          ))}
        </div>
        <div className="mt-3"><Notice>{error}</Notice></div>
      </div>
    )
  }
  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 overflow-y-auto p-4">
        <p className="text-xs text-stone-500">Ordering from</p>
        <p className="font-semibold">{cart.restaurant.name}</p>
        <ul className="mt-3 divide-y divide-stone-100">
          {items.map((item) => (
            <li key={item.dish_id} className="rise flex items-center gap-2.5 py-2.5">
              <DishArt name={item.name} />
              <div className="min-w-0 flex-1 text-[13px]">
                <p className="flex items-start gap-1.5 leading-snug font-semibold">
                  <span className="mt-0.5"><DietMark type={item.veg_type} /></span>
                  {item.name}
                </p>
                <p className="mt-0.5 text-stone-500 tabular-nums">
                  ₹{item.line_total}
                  {item.quantity > 1 && <span className="text-stone-400"> · ₹{item.unit_price} each</span>}
                </p>
              </div>
              <div className="flex items-center overflow-hidden rounded-lg border border-brand-500 bg-white">
                <button type="button" className={step} disabled={busy} aria-label={`One less ${item.name}`}
                  onClick={() => onChange(item.dish_id, item.quantity - 1)}>
                  <Icon name="minus" className="h-3.5 w-3.5" />
                </button>
                <span aria-label={`Quantity of ${item.name}`} className="w-6 text-center text-sm font-bold text-brand-700 tabular-nums">
                  {item.quantity}
                </span>
                <button type="button" className={step} disabled={busy || item.quantity >= 50}
                  aria-label={`One more ${item.name}`} onClick={() => onChange(item.dish_id, item.quantity + 1)}>
                  <Icon name="plus" className="h-3.5 w-3.5" />
                </button>
              </div>
            </li>
          ))}
        </ul>
        {cart.warnings.map((warning) => (
          <p key={warning} className="mt-2 rounded-lg bg-amber-50 p-2 text-xs text-amber-900">{warning}</p>
        ))}
        <button type="button" onClick={onClear} disabled={busy}
          className="mt-2 text-xs text-stone-500 underline underline-offset-2 hover:text-red-700">
          Empty cart
        </button>
      </div>
      <div className="border-t border-stone-200 bg-stone-50 p-4">
        <p className="flex justify-between text-base font-semibold">
          <span>To pay</span>
          <span className="tabular-nums">₹{cart.total}</span>
        </p>
        {cart.max_total && <p className="text-xs text-stone-500">Your limit for this order: ₹{cart.max_total}</p>}
        <BudgetBar total={cart.total} budget={budget} />
        <div className="mt-2"><Notice>{error}</Notice></div>
        <Checkout cart={cart} busy={busy} onPlaced={onPlaced} />
      </div>
    </div>
  )
}
