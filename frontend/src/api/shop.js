import { request } from './client.js'

export const getCart = () => request('/api/cart')
export const setQuantity = (dishId, quantity) =>
  request('/api/cart/items', { method: 'POST', body: { dish_id: dishId, quantity, mode: 'set' } })
export const clearCart = () => request('/api/cart', { method: 'DELETE' })

export const getOrders = () => request('/api/orders')
export const cancelOrder = (orderId) => request(`/api/orders/${orderId}/cancel`, { method: 'POST' })
export const addDish = (dishId, replaceCart = false, quantity = 1) =>
  request('/api/cart/items', {
    method: 'POST',
    body: { dish_id: dishId, replace_cart: replaceCart, quantity },
  })
export const previewOrder = () => request('/api/cart/preview', { method: 'POST', body: {} })
export const placeOrder = (confirmationId, acknowledgeHighValue, acknowledgeOverBudget) =>
  request('/api/orders', {
    method: 'POST',
    body: {
      confirmation_id: confirmationId,
      acknowledge_high_value: acknowledgeHighValue,
      acknowledge_over_budget: acknowledgeOverBudget,
    },
  })

