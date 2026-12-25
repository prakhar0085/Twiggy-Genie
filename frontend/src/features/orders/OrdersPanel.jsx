import { Card, Notice } from '../../components/ui.jsx'
import { STATUS_LABELS, isActive } from './status.js'

export default function OrdersPanel({ orders, error, onCancel }) {
  if (!orders.length && !error) return null
  return (
    <Card title="Your orders">
      <ul className="space-y-3">
        {orders.map((order) => (
          <li key={order.order_id} className="text-sm">
            <div className="flex justify-between gap-3">
              <span className="font-medium">{order.restaurant.name}</span>
              <span>₹{order.total}</span>
            </div>
            <p className={isActive(order) ? 'text-orange-700' : 'text-gray-500'}>
              {STATUS_LABELS[order.status]}
              {isActive(order) && ` · about ${order.eta_minutes} min`}
            </p>
            <p className="text-gray-500">
              {order.items.map((item) => `${item.quantity} × ${item.name}`).join(', ')}
            </p>
            {order.can_cancel && (
              <button type="button" onClick={() => onCancel(order.order_id)}
                className="text-red-700 underline">
                Cancel order
              </button>
            )}
          </li>
        ))}
      </ul>
      <div className="mt-2"><Notice>{error}</Notice></div>
    </Card>
  )
}
