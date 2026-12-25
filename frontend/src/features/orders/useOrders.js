import { useCallback, useEffect, useRef, useState } from 'react'

import { cancelOrder, getOrders } from '../../api/shop.js'
import { isActive } from './status.js'

// Keeps recent orders current. While one is in progress the server pushes changes.
export default function useOrders(onStatusChange) {
  const [orders, setOrders] = useState([])
  const [error, setError] = useState('')
  const known = useRef(new Map())
  const notify = useRef(onStatusChange)

  useEffect(() => {
    notify.current = onStatusChange
  })

  const show = useCallback((latest) => {
    for (const order of latest) {
      const before = known.current.get(order.order_id)
      if (before && before !== order.status) notify.current(order)
      known.current.set(order.order_id, order.status)
    }
    setOrders(latest.slice(0, 5))
  }, [])

  const refresh = useCallback(
    () => getOrders().then(show).catch((problem) => setError(problem.message)),
    [show],
  )

  useEffect(() => {
    refresh()
  }, [refresh])

  const active = orders.some(isActive)
  useEffect(() => {
    if (!active) return undefined
    const source = new EventSource('/api/orders/stream')
    source.addEventListener('orders', (event) => show(JSON.parse(event.data)))
    source.addEventListener('done', () => source.close())
    return () => source.close()
  }, [active, show])

  async function cancel(orderId) {
    setError('')
    try {
      await cancelOrder(orderId)
    } catch (problem) {
      setError(problem.message)
    }
    await refresh()
  }

  // A brand new order has no "before", so record it as placed to announce later steps.
  const placed = (orderId) => {
    known.current.set(orderId, 'PLACED')
    return refresh()
  }

  return { orders, error, cancel, placed }
}
