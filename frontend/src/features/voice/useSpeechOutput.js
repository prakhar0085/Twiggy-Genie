import { useEffect, useRef, useState } from 'react'

const synth = window.speechSynthesis
const KEY = 'twiggy.speak'

// Markdown and symbols read badly aloud.
const spoken = (text) =>
  text
    .replace(/[*_`#|>]/g, '')
    .replace(/^\s*-\s+/gm, '')
    .replace(/₹\s?(\d+)/g, '$1 rupees')
    .replace(/\n+/g, '. ')

// Reads each new reply aloud when the user has switched this on.
export default function useSpeechOutput(messages) {
  const [enabled, setEnabled] = useState(() => localStorage.getItem(KEY) === 'on')
  const last = messages.at(-1)
  const done = useRef(null)

  useEffect(() => {
    // Only replies received now, not the history loaded after a refresh.
    if (!synth || !last?.live || last.role !== 'assistant' || last.pending) return
    const text = last.error ?? last.text
    if (!enabled || !text || done.current === text) return
    done.current = text
    synth.cancel()
    const utterance = new SpeechSynthesisUtterance(spoken(text))
    utterance.lang = 'en-IN'
    synth.speak(utterance)
  }, [enabled, last])

  useEffect(() => () => synth?.cancel(), [])

  function toggle() {
    const next = !enabled
    localStorage.setItem(KEY, next ? 'on' : 'off')
    if (!next) synth.cancel()
    done.current = last?.text ?? null // switching on should not read old replies
    setEnabled(next)
  }

  return { supported: Boolean(synth), enabled, toggle }
}
