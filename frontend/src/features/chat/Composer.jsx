import { forwardRef, useState } from 'react'

import Icon from '../../components/Icon.jsx'
import useSpeechInput from '../voice/useSpeechInput.js'

// `confirming` is true while Genie waits for a yes: then spoken words are only typed,
// and the user presses Send, so a misheard word cannot place an order.
const Composer = forwardRef(function Composer({ busy, confirming, onSend }, ref) {
  const [draft, setDraft] = useState('')
  const voice = useSpeechInput({
    onText: setDraft,
    onDone: (heard) => {
      if (confirming || busy) return
      setDraft('')
      onSend(heard)
    },
  })

  function submit(event) {
    event.preventDefault()
    const text = draft.trim()
    if (!text || busy) return
    setDraft('')
    onSend(text)
  }

  return (
    <>
    {(voice.listening || voice.error || (confirming && voice.supported)) && (
      <p role="status" className={`mb-1.5 text-xs ${voice.error ? 'text-red-700' : 'text-stone-500'}`}>
        {voice.error ||
          (voice.listening ? 'Listening… speak your order' : 'If you answer by voice, check the words and press Send.')}
      </p>
    )}
    <form onSubmit={submit}
      className="flex items-center gap-2 rounded-2xl border border-stone-300 bg-white p-1.5 pl-4 transition-colors focus-within:border-stone-500">
      <input ref={ref} value={draft} maxLength={1000} aria-label="Message"
        placeholder="What are you craving?" onChange={(event) => setDraft(event.target.value)}
        className="min-w-0 flex-1 bg-transparent py-1 text-sm placeholder:text-stone-400 focus-visible:outline-none" />
      {voice.supported && (
        <button type="button" onClick={voice.toggle} disabled={busy} aria-pressed={voice.listening}
          aria-label={voice.listening ? 'Stop listening' : 'Voice input'}
          title="Voice input. Your browser may send the audio to its speech service."
          className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl transition-colors disabled:opacity-40 ${voice.listening ? 'animate-pulse bg-red-600 text-white' : 'text-stone-500 hover:bg-stone-100 hover:text-ink'}`}>
          <Icon name="mic" />
        </button>
      )}
      <button type="submit" aria-label="Send" disabled={busy || !draft.trim()}
        className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-600 text-white transition-colors hover:bg-brand-700 disabled:bg-stone-200 disabled:text-stone-400">
        <Icon name="send" />
      </button>
    </form>
    </>
  )
})

export default Composer
