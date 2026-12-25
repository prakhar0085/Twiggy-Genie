import { useEffect, useState } from 'react'

import { getConversation, sendMessage } from '../../api/chat.js'

// Updates one reply with the next event of its stream.
function apply(reply, name, data) {
  switch (name) {
    case 'token':
      return { ...reply, text: reply.text + data.text }
    case 'tool_start':
      // Words written before a tool call were only the model thinking aloud.
      return { ...reply, text: '', tools: [...reply.tools, { ...data, status: 'running' }] }
    case 'tool_end':
      return { ...reply, tools: reply.tools.map((t) => (t.id === data.id ? { ...t, ...data } : t)) }
    case 'preview':
      return { ...reply, preview: data }
    case 'reply':
      return { ...reply, text: data.text, awaitingYes: data.awaiting_yes }
    case 'error':
      return { ...reply, error: data.message }
    case 'done':
      return { ...reply, pending: false }
    default:
      return reply
  }
}

export default function useChat(userId) {
  const storageKey = `twiggy.conversation.${userId}`
  const [conversationId, setConversationId] = useState(() => localStorage.getItem(storageKey))
  const [messages, setMessages] = useState([])
  const [busy, setBusy] = useState(false)

  // Show the saved chat again after a reload.
  useEffect(() => {
    const saved = localStorage.getItem(storageKey)
    if (!saved) return
    getConversation(saved)
      .then((said) => setMessages(said.map((m) => ({ ...m, tools: [] }))))
      .catch((error) => {
        if (error.status === 404) {
          localStorage.removeItem(storageKey)
          setConversationId(null)
        }
      })
  }, [storageKey])

  async function send(text) {
    const reply = { role: 'assistant', text: '', tools: [], pending: true }
    setMessages((all) => [...all, { role: 'user', text, tools: [] }, reply])
    setBusy(true)
    const update = (change) =>
      setMessages((all) => [...all.slice(0, -1), change(all.at(-1))])
    try {
      await sendMessage(text, conversationId, (name, data) => {
        if (name === 'conversation') {
          localStorage.setItem(storageKey, data.id)
          setConversationId(data.id)
        } else {
          update((current) => apply(current, name, data))
        }
      })
    } catch (error) {
      update((current) => ({ ...current, error: error.message }))
    } finally {
      update((current) => ({ ...current, pending: false }))
      setBusy(false)
    }
  }

  function reset() {
    localStorage.removeItem(storageKey)
    setConversationId(null)
    setMessages([])
  }

  return { messages, busy, send, reset }
}
