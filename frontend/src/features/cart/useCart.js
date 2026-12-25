import { useCallback, useEffect, useState } from 'react'

import { clearCart, getCart, setQuantity } from '../../api/shop.js'

export default function useCart() {
  const [cart, setCart] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getCart().then(setCart).catch((problem) => setError(problem.message))
  }, [])

  const run = useCallback(async (action) => {
    setBusy(true)
    setError('')
    try {
      setCart(await action())
      return true
    } catch (problem) {
      setError(
        problem.code === 'OVER_LIMIT'
          ? `${problem.message} To raise it, tell Genie "raise the limit to" an amount.`
          : problem.message,
      )
      return false
    } finally {
      setBusy(false)
    }
  }, [])

  return {
    cart,
    error,
    busy,
    setCart, // the chat pushes the cart after each reply
    change: (dishId, quantity) => run(() => setQuantity(dishId, quantity)),
    clear: () => run(clearCart),
  }
}
