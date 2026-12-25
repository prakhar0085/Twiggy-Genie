export default function PreviewCard({ preview }) {
  const { restaurant, items, total, eta_minutes: eta, address, warnings } = preview
  const where = [address.address_line, address.city].filter(Boolean).join(', ')
  return (
    <div className="rounded-xl border border-orange-200 bg-orange-50 p-4">
      <p className="text-sm font-semibold text-orange-800">Order preview · {restaurant.name}</p>
      <ul className="mt-2 space-y-1">
        {items.map((item) => (
          <li key={item.dish_id} className="flex justify-between gap-4">
            <span>{item.quantity} × {item.name}</span>
            <span>₹{item.line_total}</span>
          </li>
        ))}
      </ul>
      <p className="mt-2 flex justify-between border-t border-orange-200 pt-2 font-semibold">
        <span>Total</span>
        <span>₹{total}</span>
      </p>
      <p className="mt-1 text-sm text-gray-600">About {eta} minutes, to {where}</p>
      {warnings.map((warning) => (
        <p key={warning} className="mt-1 text-sm text-amber-800">{warning}</p>
      ))}
    </div>
  )
}
