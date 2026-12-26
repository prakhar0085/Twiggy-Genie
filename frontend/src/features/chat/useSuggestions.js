import { useEffect, useState } from 'react'

import { request } from '../../api/client.js'

// What suits this time of day. Until it loads, or if it fails, there are no ideas
// and the screen shows its general examples.
export default function useSuggestions() {
  const [suggestions, setSuggestions] = useState({ meal: '', ideas: [] })

  useEffect(() => {
    request('/api/suggestions').then(setSuggestions).catch(() => {})
  }, [])

  return suggestions
}
