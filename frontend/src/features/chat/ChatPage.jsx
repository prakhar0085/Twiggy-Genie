import { useEffect, useRef, useState } from 'react'

import { useAuth } from '../../app/auth.jsx'
import Icon from '../../components/Icon.jsx'
import { Button } from '../../components/ui.jsx'
import CartPanel from '../cart/CartPanel.jsx'
import useCart from '../cart/useCart.js'
import OrdersPanel from '../orders/OrdersPanel.jsx'
import { STATUS_LABELS } from '../orders/status.js'
import useOrders from '../orders/useOrders.js'
import Composer from './Composer.jsx'
import Message from './Message.jsx'
import QuickReplies from './QuickReplies.jsx'
import SidePanel from './SidePanel.jsx'
import Welcome from './Welcome.jsx'
import useChat from './useChat.js'
import useSuggestions from './useSuggestions.js'
import useSpeechOutput from '../voice/useSpeechOutput.js'

export default function ChatPage() {
  const { user } = useAuth()
  const cart = useCart()
  // The order hook needs the chat to announce updates, and the chat needs the order hook.
  const announceRef = useRef(() => {})
  const orders = useOrders((order) =>
    announceRef.current(`${order.restaurant.name}: ${STATUS_LABELS[order.status].toLowerCase()}`),
  )
  const [tab, setTab] = useState('cart')
  const chat = useChat(user.id, {
    onCart: cart.setCart,
    onOrder: (orderId) => {
      setTab('orders')
      orders.placed(orderId)
    },
  })
  const { messages, busy, send, reset } = chat
  useEffect(() => {
    announceRef.current = chat.announce
  })

  const [panelOpen, setPanelOpen] = useState(false) // the side panel on small screens
  const input = useRef(null)
  const list = useRef(null)
  const [scrolledUp, setScrolledUp] = useState(false)

  useEffect(() => {
    const box = list.current
    box.scrollTop = box.scrollHeight
    // Keep the newest words in view, unless the user has scrolled up to read.
    const watcher = new MutationObserver(() => {
      if (box.scrollHeight - box.scrollTop - box.clientHeight < 160) box.scrollTop = box.scrollHeight
    })
    watcher.observe(box, { childList: true, subtree: true, characterData: true })
    return () => watcher.disconnect()
  }, [messages])

  // A successful edit makes the preview on screen out of date.
  const editCart = async (action) => {
    if (await action()) chat.dropAwaiting()
  }

  // Editing from a card or the cart makes any preview in the chat stale.
  const addFromCard = async (dishId, replace) => {
    const result = await cart.add(dishId, replace)
    if (result.ok) chat.dropAwaiting()
    return result
  }
  const reorder = async (order) => {
    setTab('cart')
    for (const [index, item] of order.items.entries()) {
      // The first dish replaces whatever is there; the rules are checked for each.
      const result = await cart.add(item.dish_id, index === 0, item.quantity)
      if (!result.ok) {
        chat.announce(result.message)
        break
      }
    }
    chat.dropAwaiting()
  }
  const orderPlaced = async (order) => {
    setTab('orders')
    chat.dropAwaiting()
    chat.announce(`Order placed: ₹${order.total}, about ${order.eta_minutes} min`)
    await Promise.all([cart.refresh(), orders.placed(order.order_id)])
  }
  const speech = useSpeechOutput(messages)
  const suggestions = useSuggestions()
  const last = messages.at(-1)
  const lastReply = messages.findLast((m) => m.role === 'assistant')
  const onScroll = (event) => {
    const box = event.currentTarget
    setScrolledUp(box.scrollHeight - box.scrollTop - box.clientHeight > 200)
  }
  const waiting = last?.awaitingYes && !busy
  const { diet, city, allergens } = user.profile
  const chips = [
    diet === 'nonveg' ? 'Non-veg' : diet[0].toUpperCase() + diet.slice(1),
    city,
    ...allergens.map((a) => `No ${a.replaceAll('_', ' ')}`),
  ]
  const count = cart.cart?.items.reduce((sum, item) => sum + item.quantity, 0) ?? 0

  return (
    <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_27rem]">
      <section aria-label="Chat with Genie"
        className="flex h-[calc(100dvh-3.5rem-1px)] flex-col overflow-hidden bg-white">
        <header className="flex h-12 shrink-0 items-center gap-3 border-b border-stone-200 px-4">
          <span className="grid h-8 w-8 place-items-center rounded-md bg-brand-600 text-xs font-bold text-white">G</span>
          <div className="mr-auto min-w-0">
            <p className="text-sm font-semibold">Genie</p>
            <p className="flex items-center gap-1.5 truncate text-xs text-stone-500">
              <span className={`h-1.5 w-1.5 shrink-0 rounded-sm ${busy ? 'animate-pulse bg-amber-500' : 'bg-green-600'}`} />
              {busy ? 'Working on it' : chips.join(' · ')}
            </p>
          </div>
          <button type="button" onClick={() => setPanelOpen(!panelOpen)} aria-expanded={panelOpen}
            className="flex items-center gap-1.5 rounded-lg border border-stone-300 px-3 py-1.5 text-sm font-medium lg:hidden">
            <Icon name="bag" />
            {count > 0 ? `${count} · ₹${cart.cart.total}` : 'Cart'}
          </button>
          {speech.supported && (
            <button type="button" onClick={speech.toggle} aria-pressed={speech.enabled}
              aria-label="Read replies aloud" title={speech.enabled ? 'Replies are read aloud' : 'Read replies aloud'}
              className={`grid h-9 w-9 place-items-center rounded-lg border ${speech.enabled ? 'border-brand-600 bg-brand-50 text-brand-700' : 'border-stone-300 text-stone-500 hover:text-ink'}`}>
              <Icon name={speech.enabled ? 'speaker' : 'mute'} />
            </button>
          )}
          {messages.length > 0 && (
            <Button type="button" variant="secondary" onClick={reset} disabled={busy}>New chat</Button>
          )}
        </header>

        <div className="relative min-h-0 flex-1 bg-paper">
          <div ref={list} onScroll={onScroll} aria-live="polite" className="h-full overflow-y-auto scroll-smooth">
            {/* One centred column, shared with the message box below. */}
            <div data-column className={`mx-auto w-full max-w-2xl space-y-4 px-4 py-4 ${messages.length ? '' : 'h-full'}`}>
            {messages.length === 0 && <Welcome meal={suggestions.meal} ideas={suggestions.ideas} onPick={send} />}
            {messages.map((message, index) => {
              const open = waiting && message === last
              return (
                <Message key={index} message={message} latest={message === lastReply}
                  shop={{ cart: cart.cart, busy: cart.busy || busy, onAdd: addFromCard }}
                  onConfirm={open ? () => send('yes') : undefined}
                  onChange={() => input.current.focus()} />
              )
            })}
            {waiting && !last.preview && (
              <div className="flex gap-2 pl-10">
                <Button type="button" onClick={() => send('yes')}>Yes, go ahead</Button>
                <Button type="button" variant="secondary" onClick={() => send('no')}>No</Button>
              </div>
            )}
            </div>
          </div>
          {scrolledUp && (
            <button type="button" onClick={() => list.current.scrollTo({ top: list.current.scrollHeight })}
              className="rise absolute bottom-3 left-1/2 -translate-x-1/2 rounded-md border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium shadow-md hover:border-stone-400">
              ↓ Latest
            </button>
          )}
        </div>

        <div className="border-t border-stone-200 py-3">
          <div className="mx-auto w-full max-w-2xl px-4">
          {messages.length > 0 && (
            <QuickReplies hasCart={count > 0} hasOrders={orders.orders.length > 0}
              lastReply={lastReply} ideas={suggestions.ideas} disabled={busy} onPick={send} />
          )}
          <Composer ref={input} busy={busy} confirming={Boolean(waiting)} onSend={send} />
          </div>
        </div>
      </section>

      <aside aria-label="Cart and orders"
        className={`${panelOpen ? 'fixed inset-x-0 bottom-0 z-20 flex h-[80dvh] flex-col border-t border-stone-300 bg-paper p-3 shadow-2xl' : 'hidden'} lg:static lg:flex lg:h-[calc(100dvh-3.5rem-1px)] lg:flex-col lg:border-t-0 lg:border-l lg:border-stone-200 lg:bg-white lg:p-0 lg:shadow-none`}>
        {panelOpen && (
          <Button type="button" variant="secondary" className="mb-2 w-full lg:hidden" onClick={() => setPanelOpen(false)}>
            Close
          </Button>
        )}
        <div className="min-h-0 flex-1">
          <SidePanel tab={tab} onSelect={setTab} cartCount={count} orders={orders.orders}
            cart={
              <CartPanel cart={cart.cart} budget={user.profile.default_budget} error={cart.error}
                busy={cart.busy || busy}
                onChange={(id, quantity) => editCart(() => cart.change(id, quantity))}
                onClear={() => editCart(cart.clear)} onPlaced={orderPlaced} onSuggest={send} />
            }
            list={
              <OrdersPanel orders={orders.orders} error={orders.error} busy={cart.busy || busy}
                onCancel={orders.cancel} onReorder={reorder} />
            } />
        </div>
      </aside>
    </div>
  )
}
