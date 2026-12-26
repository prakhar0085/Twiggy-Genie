import Icon from '../../components/Icon.jsx'
import { Button } from '../../components/ui.jsx'

// The receipt the user approves. The buttons show only while this preview is waiting.
export default function PreviewCard({ preview, onConfirm, onChange }) {
  const { restaurant, items, total, eta_minutes: eta, address, warnings } = preview
  const where = [address.address_line, address.city].filter(Boolean).join(', ')
  return (
    <section aria-label="Order preview" className="rise max-w-md overflow-hidden rounded-xl border border-stone-200 bg-white">
      <header className="border-b border-stone-100 px-4 py-3">
        <p className="text-xs font-medium text-stone-500">Order preview</p>
        <p className="font-semibold">{restaurant.name}</p>
        <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs text-stone-500">
          <span className="flex items-center gap-1"><Icon name="clock" className="h-3.5 w-3.5" />About {eta} min</span>
          <span className="flex items-center gap-1"><Icon name="pin" className="h-3.5 w-3.5" />{where}</span>
        </p>
      </header>
      <ul className="space-y-2 px-4 py-3 text-sm">
        {items.map((item) => (
          <li key={item.dish_id} className="flex gap-3">
            <span className="text-stone-500 tabular-nums">{item.quantity}×</span>
            <span className="flex-1">{item.name}</span>
            <span className="tabular-nums">₹{item.line_total}</span>
          </li>
        ))}
      </ul>
      <p className="mx-4 flex justify-between border-t border-dashed border-stone-300 py-3 font-semibold">
        <span>Total</span>
        <span className="tabular-nums">₹{total}</span>
      </p>
      {warnings.length > 0 && (
        <div className="border-t border-amber-100 bg-amber-50 px-4 py-2 text-xs text-amber-900">
          {warnings.map((warning) => <p key={warning}>{warning}</p>)}
        </div>
      )}
      {onConfirm && (
        <div className="flex gap-2 border-t border-stone-100 p-3">
          <Button type="button" className="flex-1" onClick={onConfirm}>Yes, place order · ₹{total}</Button>
          <Button type="button" variant="secondary" onClick={onChange}>Change</Button>
        </div>
      )}
    </section>
  )
}
