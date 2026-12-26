import { useEffect, useRef, useState } from 'react'

const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition

const PROBLEMS = {
  'not-allowed': 'Allow microphone access to order by voice.',
  'service-not-allowed': 'Voice input is blocked in this browser.',
  'no-speech': 'I did not hear anything. Try again.',
  'audio-capture': 'No microphone was found.',
  network: 'Voice recognition needs an internet connection.',
}

// One sentence of dictation. `onText` gets the words as they arrive, then `onDone`
// gets the final sentence once.
export default function useSpeechInput({ onText, onDone }) {
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const session = useRef(null)
  const handlers = useRef({ onText, onDone })

  useEffect(() => {
    handlers.current = { onText, onDone }
  })
  useEffect(() => () => session.current?.abort(), [])

  function start() {
    const recognition = new Recognition()
    recognition.lang = 'en-IN' // also copes with Hindi words in English sentences
    recognition.interimResults = true
    let heard = ''
    recognition.onresult = (event) => {
      heard = [...event.results].map((result) => result[0].transcript).join(' ').trim()
      handlers.current.onText(heard)
    }
    recognition.onerror = (event) => {
      if (event.error !== 'aborted') setError(PROBLEMS[event.error] ?? 'Voice input failed. Type instead.')
      heard = ''
    }
    recognition.onend = () => {
      setListening(false)
      if (heard) handlers.current.onDone(heard)
    }
    setError('')
    window.speechSynthesis?.cancel() // or the microphone hears Genie talking
    session.current = recognition
    recognition.start()
    setListening(true)
  }

  return {
    supported: Boolean(Recognition),
    listening,
    error,
    toggle: () => (listening ? session.current?.stop() : start()),
  }
}
