import { Card, Notice } from '../../components/ui.jsx'

const step = 'h-7 w-7 rounded-full border border-gray-300 bg-white hover:bg-gray-50 disabled:opacity-40'

export default function CartPanel({ cart, error, busy, onChange, onClear }) {
  return (
    <Card title="Your cart">
      {!cart?.items.length ? (
        <p className="text-sm text-gray-500">Empty. Ask Genie for something.</p>
      ) : (
        <>
          <p className="mb-2 text-sm text-gray-600">{cart.restaurant.name}</p>
          <ul className="space-y-3">
            {cart.items.map((item) => (
              <li key={item.dish_id} className="text-sm">
                <div className="flex justify-between gap-3">
                  <span>{item.name}</span>
                  <span className="font-medium">₹{item.line_total}</span>
                </div>
                <div className="mt-1 flex items-center gap-2">
                  <button type="button" className={step} disabled={busy}
                    aria-label={`One less ${item.name}`}
                    onClick={() => onChange(item.dish_id, item.quantity - 1)}>−</button>
                  <span aria-label={`Quantity of ${item.name}`}>{item.quantity}</span>
                  <button type="button" className={step} disabled={busy || item.quantity >= 50}
                    aria-label={`One more ${item.name}`}
                    onClick={() => onChange(item.dish_id, item.quantity + 1)}>+</button>
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-3 flex justify-between border-t border-gray-200 pt-2 font-semibold">
            <span>Total</span>
            <span>₹{cart.total}</span>
          </p>
          {cart.max_total && (
            <p className="text-xs text-gray-500">Your limit for this order: ₹{cart.max_total}</p>
          )}
          {cart.warnings.map((warning) => (
            <p key={warning} className="mt-1 text-xs text-amber-800">{warning}</p>
          ))}
          <button type="button" onClick={onClear} disabled={busy}
            className="mt-2 text-sm text-gray-500 underline hover:text-red-700">
            Empty cart
          </button>
        </>
      )}
      <div className="mt-2"><Notice>{error}</Notice></div>
    </Card>
  )
}
