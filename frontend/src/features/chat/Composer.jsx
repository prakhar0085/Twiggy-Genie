import { forwardRef, useState } from 'react'

import Icon from '../../components/Icon.jsx'

const Composer = forwardRef(function Composer({ busy, onSend }, ref) {
  const [draft, setDraft] = useState('')

  function submit(event) {
    event.preventDefault()
    const text = draft.trim()
    if (!text || busy) return
    setDraft('')
    onSend(text)
  }

  return (
    <form onSubmit={submit}
      className="flex items-center gap-2 rounded-2xl border border-stone-300 bg-white p-1.5 pl-4 transition-colors focus-within:border-stone-500">
      <input ref={ref} value={draft} maxLength={1000} aria-label="Message"
        placeholder="What are you craving?" onChange={(event) => setDraft(event.target.value)}
        className="min-w-0 flex-1 bg-transparent py-1 text-sm placeholder:text-stone-400 focus-visible:outline-none" />
      <button type="submit" aria-label="Send" disabled={busy || !draft.trim()}
        className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-600 text-white transition-colors hover:bg-brand-700 disabled:bg-stone-200 disabled:text-stone-400">
        <Icon name="send" />
      </button>
    </form>
  )
})

export default Composer
