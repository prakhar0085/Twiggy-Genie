import { useEffect, useState } from 'react'

import { placeOrder, previewOrder } from '../../api/shop.js'
import { Button, Notice } from '../../components/ui.jsx'

// Ordering from the cart without the chat. It uses the same preview and confirmation
// id as Genie, so the same rules apply.
export default function Checkout({ cart, busy, onPlaced }) {
  const [preview, setPreview] = useState(null)
  const [acknowledged, setAcknowledged] = useState(false)
  const [working, setWorking] = useState(false)
  const [error, setError] = useState('')

  // Any change to the cart makes the preview stale.
  const signature = cart.items.map((i) => `${i.dish_id}:${i.quantity}`).join()
  useEffect(() => {
    setPreview(null)
    setAcknowledged(false)
    setError('')
  }, [signature])

  async function run(action) {
    setWorking(true)
    setError('')
    try {
      await action()
    } catch (problem) {
      setPreview(null)
      setError(problem.message)
    } finally {
      setWorking(false)
    }
  }

  const review = () => run(async () => setPreview(await previewOrder()))

  function confirm() {
    if (preview.requires_high_value_ack && !acknowledged) {
      setAcknowledged(true)
      return
    }
    run(async () => {
      // The budget warning is on screen, so this tap accepts it.
      const order = await placeOrder(
        preview.confirmation_id,
        preview.requires_high_value_ack,
        preview.over_budget,
      )
      await onPlaced(order)
    })
  }

  return (
    <div className="mt-3 space-y-2">
      <Notice>{error}</Notice>
      {!preview ? (
        <Button type="button" className="w-full" onClick={review} disabled={busy || working}>
          {working ? 'Checking…' : 'Review order'}
        </Button>
      ) : (
        <div className="rise rounded-lg border border-brand-100 bg-brand-50 p-3 text-sm">
          <p className="font-medium">
            ₹{preview.total}, about {preview.eta_minutes} min to{' '}
            {[preview.address.address_line, preview.address.city].filter(Boolean).join(', ')}
          </p>
          {preview.warnings.map((warning) => (
            <p key={warning} className="mt-1 text-xs text-amber-900">{warning}</p>
          ))}
          <div className="mt-2 flex gap-2">
            <Button type="button" className="flex-1" onClick={confirm} disabled={busy || working}>
              {acknowledged ? 'Tap again to confirm' : `Place order · ₹${preview.total}`}
            </Button>
            <Button type="button" variant="secondary" onClick={() => setPreview(null)}>
              Back
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
