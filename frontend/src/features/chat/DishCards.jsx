import { useState } from 'react'

import DietMark from '../../components/DietMark.jsx'
import DishArt from '../../components/DishArt.jsx'

const SPICE = ['Not spicy', 'Mild', 'Mild', 'Spicy', 'Very spicy', 'Extra spicy']

function DishCard({ dish, inCart, busy, onAdd }) {
  const [problem, setProblem] = useState(null)

  async function add(replace = false) {
    setProblem(null)
    const result = await onAdd(dish.id, replace)
    if (!result.ok) setProblem(result)
  }

  return (
    <li className={`rise rounded-xl border bg-white p-2.5 transition-colors ${inCart ? 'border-brand-500' : 'border-stone-200 hover:border-stone-400'}`}>
      <div className="flex gap-2.5">
        <DishArt name={dish.name} className="h-14 w-14" />
        <div className="min-w-0 flex-1">
          <p className="flex items-center gap-1.5">
            <DietMark type={dish.veg_type} />
            <span className="text-[13px] leading-snug font-semibold">{dish.name}</span>
          </p>
          <p className="truncate text-xs text-stone-500">{dish.restaurant}</p>
          <p className="truncate text-xs text-stone-400">{dish.eta_minutes} min · {SPICE[dish.spice_level]}</p>
        </div>
      </div>
      <div className="mt-2 flex items-center justify-between">
        <span className="text-sm font-semibold tabular-nums">₹{dish.price}</span>
        <button type="button" disabled={busy} onClick={() => add()}
          aria-label={`Add ${dish.name} from ${dish.restaurant}`}
          className={`min-w-20 rounded-lg border border-brand-600 px-3 py-1 text-xs font-bold transition-colors disabled:opacity-40 ${inCart ? 'bg-brand-600 text-white' : 'text-brand-700 hover:bg-brand-50'}`}>
          {inCart ? `In cart · ${inCart}  +` : 'ADD'}
        </button>
      </div>
      {problem && (
        <div role="alert" className="mt-2 rounded-lg bg-amber-50 p-2 text-xs text-amber-900">
          {problem.code === 'DIFFERENT_RESTAURANT' ? 'Your cart has food from another restaurant.' : problem.message}
          {problem.code === 'DIFFERENT_RESTAURANT' && (
            <button type="button" onClick={() => add(true)} className="mt-1 block font-semibold underline">
              Empty cart and add this
            </button>
          )}
        </div>
      )}
    </li>
  )
}

export default function DishCards({ dishes, cart, busy, onAdd }) {
  const quantity = (id) => cart?.items.find((item) => item.dish_id === id)?.quantity ?? 0
  return (
    <ul aria-label="Dishes found" className="mt-3 grid gap-2 sm:grid-cols-2">
      {dishes.map((dish) => (
        <DishCard key={dish.id} dish={dish} inCart={quantity(dish.id)} busy={busy} onAdd={onAdd} />
      ))}
    </ul>
  )
}
