import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { conversationSocket } from './api'

export default function Composer({
  id, token, messages, activities, list, entry = {}, updateDraft, setHistoryId, connectedId,
}) {
  const socket = useRef(null)
  const denied = messages.denied || activities.denied || false
  const [state, setState] = useState('Connecting')
  const { draft = '', pending, error } = entry
  // Only a send on this mounted socket can still be in flight.
  const [sending, setSending] = useState(false)
  const unconfirmed = 'Delivery unconfirmed. Retry when connected.'

  function fail(message) {
    setSending(false)
    updateDraft({ draft, pending, error: message })
  }

  const sync = useEffectEvent(() => {
    messages.reload()
    activities.reload()
    list.reload()
  })

  const receive = useEffectEvent(({ event, data, message }) => {
    if (event === 'error') {
      if (sending) fail(typeof message === 'string' && message ? message : 'Unable to send message.')
      return
    }
    if (data?.conversation_id !== id || typeof data.id !== 'string' || !data.id ||
        typeof data.created_at !== 'string' || !Number.isFinite(Date.parse(data.created_at))) return
    if (event === 'conversation_activity') {
      if (typeof data.event_type !== 'string' || (data.note != null && typeof data.note !== 'string')) return
      if ([data.actor_id, data.target_agent_id, data.previous_agent_id].some(value => value != null && typeof value !== 'string')) return
      activities.append(data)
      if (data.event_type !== 'responder_changed') list.reload()
    } else if (event === 'new_message' || event === 'message_saved') {
      if (typeof data.content !== 'string' || typeof data.sender_name !== 'string' ||
          typeof data.client_message_id !== 'string' || !['staff', 'visitor'].includes(data.sender_type)) return
      messages.append(data)
      list.replace(id, row => Date.parse(row.last_message_at) >= Date.parse(data.created_at)
        ? row : { ...row, last_message_at: data.created_at })
    }
  })

  // History can confirm a send whose acknowledgement was lost.
  useEffect(() => {
    if (pending && messages.data?.some(item => item.client_message_id === pending.client_message_id)) {
      setSending(false)
      updateDraft({})
    }
  }, [pending, messages.data])

  const interrupted = useEffectEvent(() => {
    if (sending) fail(unconfirmed)
  })

  useEffect(() => {
    if (denied) {
      setHistoryId(id)
      setState('Disconnected')
      interrupted()
      return
    }
    let timer
    let attempts = 0
    // Subscribe before the initial snapshot, with an HTTP fallback for stalled handshakes.
    let started = false
    function startHistory() {
      started = true
      setHistoryId(id)
    }
    const fallback = setTimeout(startHistory, 3000)
    function connect() {
      const ws = conversationSocket(id, token)
      socket.current = ws
      ws.onopen = () => {
        clearTimeout(fallback)
        attempts = 0
        connectedId.current = id
        setState('Connected')
        if (started) sync()
        else startHistory()
      }
      ws.onmessage = event => {
        let payload
        try {
          payload = JSON.parse(event.data)
        } catch {
          return
        }
        if (payload && typeof payload.event === 'string') receive(payload)
      }
      ws.onclose = event => {
        connectedId.current = null
        socket.current = null
        interrupted()
        setState('Disconnected')
        clearTimeout(fallback)
        if (!started) startHistory()
        // Rejected handshakes can surface as 1006 instead of a policy close.
        if (event.code === 1008 || attempts >= 5) return
        timer = setTimeout(() => {
          setState('Reconnecting')
          connect()
        }, 1000 * 2 ** attempts)
        attempts++
      }
    }
    connect()
    return () => {
      clearTimeout(fallback)
      clearTimeout(timer)
      connectedId.current = null
      const ws = socket.current
      socket.current = null
      if (ws) {
        ws.onopen = ws.onmessage = ws.onclose = null
        ws.close()
      }
    }
  }, [id, token, setHistoryId, connectedId, denied])

  useEffect(() => {
    if (!sending) return
    const timer = setTimeout(() => {
      interrupted()
      socket.current?.close()
    }, 15000)
    return () => clearTimeout(timer)
  }, [sending])

  // Server errors have no message ID, so allow one outstanding send.
  function send(event) {
    event.preventDefault()
    if (sending || !draft.trim() || socket.current?.readyState !== WebSocket.OPEN) return
    const payload = pending || {
      event: 'send_message', content: draft.trim(), client_message_id: crypto.randomUUID(),
    }
    updateDraft({ draft, pending: payload })
    setSending(true)
    try {
      socket.current.send(JSON.stringify(payload))
    } catch {
      setSending(false)
      updateDraft({ draft, pending: payload, error: 'Unable to send message.' })
    }
  }

  return (
    <form onSubmit={send}>
      <div className="delivery">
        <span role="status" className={state === 'Connected' ? '' : 'offline'}>{state}</span>
        {pending && !sending && <span role="alert">{error || unconfirmed}</span>}
      </div>
      <div className="composer">
        <textarea rows="2" aria-label="Message" placeholder="Write a message" maxLength={5000}
          value={draft} readOnly={sending} onChange={event => updateDraft({ draft: event.target.value })} />
        <button className="chat-primary" disabled={state !== 'Connected' || !draft.trim() || sending}>
          {sending ? 'Sending…' : pending ? 'Retry' : 'Send'}
        </button>
      </div>
    </form>
  )
}
