import { useEffect, useState } from 'react'

const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

// Reveals a live reply gradually. Parts written by the server arrive all at once.
export default function useTypewriter(text, live) {
  const animate = live && !reduceMotion()
  const [length, setLength] = useState(() => (animate ? 0 : text.length))

  useEffect(() => {
    if (!animate || length >= text.length) return undefined
    // Faster for long replies, so none takes more than about two seconds.
    const step = Math.max(2, Math.ceil(text.length / 100))
    const timer = setTimeout(() => setLength((n) => n + step), 20)
    return () => clearTimeout(timer)
  }, [animate, length, text])

  return animate ? text.slice(0, length) : text
}
