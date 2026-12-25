import { useEffect, useRef, useState } from 'react'

import { useAuth } from '../../app/auth.jsx'
import { Button, inputClass } from '../../components/ui.jsx'
import Message from './Message.jsx'
import useChat from './useChat.js'

const SUGGESTIONS = [
  'Something spicy under ₹300 that arrives in 30 minutes',
  'A light lunch under ₹250',
  'A dessert under ₹150',
]

export default function ChatPage() {
  const { user } = useAuth()
  const { messages, busy, send, reset } = useChat(user.id)
  const [draft, setDraft] = useState('')
  const end = useRef(null)

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [messages])

  function submit(event) {
    event.preventDefault()
    const text = draft.trim()
    if (!text || busy) return
    setDraft('')
    send(text)
  }

  const last = messages.at(-1)
  const { diet, city, allergens } = user.profile

  return (
    <div className="mx-auto flex h-[calc(100vh-9rem)] max-w-3xl flex-col">
      <div className="flex items-center justify-between gap-3 pb-3 text-sm text-gray-600">
        <p>
          Ordering as {diet === 'nonveg' ? 'non-vegetarian' : diet} in {city}
          {allergens.length > 0 && ` · no ${allergens.join(', ').replaceAll('_', ' ')}`}
        </p>
        <Button type="button" variant="secondary" onClick={reset} disabled={busy}>
          New chat
        </Button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto pr-1" aria-live="polite">
        {messages.length === 0 && (
          <div className="mt-10 text-center">
            <h1 className="text-2xl font-bold">What would you like to eat?</h1>
            <div className="mt-4 flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((text) => (
                <button key={text} type="button" onClick={() => send(text)}
                  className="rounded-full border border-orange-200 bg-white px-4 py-2 text-sm hover:bg-orange-50">
                  {text}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((message, index) => (
          <Message key={index} message={message} />
        ))}
        {last?.awaitingYes && !busy && (
          <Button type="button" onClick={() => send('yes')}>Yes, go ahead</Button>
        )}
        <div ref={end} />
      </div>

      <form onSubmit={submit} className="flex gap-2 pt-3">
        <input className={`${inputClass} mt-0`} value={draft} maxLength={1000} aria-label="Message"
          placeholder="Ask for food, change your cart, or say yes to order"
          onChange={(event) => setDraft(event.target.value)} />
        <Button type="submit" disabled={busy || !draft.trim()}>Send</Button>
      </form>
    </div>
  )
}
