import Composer from './Composer'
import { useEffect, useRef, useState } from 'react'
import { errorText, staffRequest } from './api'
import './conversations.css'

const statuses = ['open', 'pending', 'resolved']
const title = value => value[0].toUpperCase() + value.slice(1)
const timestamp = value => new Date(value).toLocaleString(undefined, {
  month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
})

function mergeHistory(existing = [], incoming) {
  const rows = new Map(existing.map(item => [item.id, item]))
  for (const item of incoming) rows.set(item.id, item)
  return [...rows.values()].sort((a, b) =>
    Date.parse(a.created_at) - Date.parse(b.created_at) || a.id.localeCompare(b.id))
}

function useList(url, token, signOut, merge, enabled = true) {
  const [result, setResult] = useState({})
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    if (!url || !enabled) return
    const controller = new AbortController()
    staffRequest(token, 'get', url, undefined, controller.signal)
      .then(data => {
        if (controller.signal.aborted) return
        setResult(previous => ({
          url, data: merge && previous.url === url ? merge(previous.data, data) : data,
        }))
      })
      .catch(err => {
        if (controller.signal.aborted) return
        if (err.response?.status === 401) signOut()
        else setResult(previous => ({
          url, error: errorText(err), denied: [403, 404].includes(err.response?.status),
          data: previous.url === url ? previous.data : undefined,
        }))
      })
    return () => controller.abort()
  }, [url, token, signOut, revision, merge, enabled])
  function reload() {
    setRevision(value => value + 1)
  }
  function append(item) {
    setResult(previous => ({
      ...(previous.url === url ? previous : {}),
      url, data: merge(previous.url === url ? previous.data : undefined, [item]),
    }))
  }
  function replace(id, item) {
    setResult(previous => ({
      ...previous,
      data: previous.data.map(row => row.id === id ? (typeof item === 'function' ? item(row) : item) : row).filter(Boolean),
    }))
  }
  return { ...(result.url === url ? result : {}), reload, replace, append }
}

function LoadState({ list, empty }) {
  if (list.error) return (
    <div className="chat-state" role="alert">{list.error}<button onClick={list.reload}>Retry</button></div>
  )
  if (!list.data) return <p className="chat-state" role="status">Loading…</p>
  if (!list.data.length) return <p className="chat-state">{empty}</p>
  return null
}

function shortId(label, id) {
  return <span title={id}>{label} · {id.slice(0, 8)}</span>
}

function History({ messages, panel, visitorId }) {
  const scroll = useRef(null)
  const follow = useRef(true)
  useEffect(() => {
    if (follow.current) scroll.current.scrollTop = scroll.current.scrollHeight
  }, [messages.data, panel])
  return (
    <div className="chat-history" ref={scroll} aria-label="Message history"
      onScroll={({ currentTarget: node }) => {
        follow.current = node.scrollHeight - node.scrollTop - node.clientHeight < 64
      }}>
      <LoadState list={messages} empty="No messages yet." />
      {messages.data?.map(message => (
        <article key={message.id} className={message.sender_type}>
          <div><strong>{message.sender_type === 'visitor' ? shortId('Visitor', visitorId) : message.sender_name}</strong> · {timestamp(message.created_at)}</div>
          <p>{message.content}</p>
        </article>
      ))}
    </div>
  )
}

function Timeline({ activities, staffName }) {
  function describe(event) {
    const actor = staffName(event.actor_id)
    const from = event.previous_agent_id ? staffName(event.previous_agent_id) : 'Unassigned'
    const to = staffName(event.target_agent_id)
    switch (event.event_type) {
      case 'assigned': return <>Automatically assigned to {to}</>
      case 'transferred': return <>{actor} transferred the chat · {from} → {to}</>
      case 'resolved': return <>{actor} resolved the chat</>
      case 'reopened': return <>{actor} reopened the chat</>
      case 'responder_changed': return <>Responder changed · {event.previous_agent_id ? from : 'Former staff'} → {to}</>
    }
  }
  return (
    <section>
      <h3>Staff activity</h3>
      <LoadState list={activities} empty="No activity yet." />
      <ol className="timeline">
        {activities.data?.map(event => (
          <li key={event.id}>
            <time dateTime={event.created_at}>{timestamp(event.created_at)}</time>
            <div>{describe(event)}</div>
            {event.note && <div className="internal-note"><strong>Internal note</strong>{event.note}</div>}
          </li>
        ))}
      </ol>
    </section>
  )
}

function Transfer({ conversation, user, token, signOut, save, busy, cancel }) {
  const [target, setTarget] = useState('')
  const staff = useList(`/conversations/${conversation.id}/transfer-targets`, token, signOut)
  const options = staff.data?.filter(item => item.id !== conversation.assigned_to)
  const selected = options?.some(item => item.id === target) ? target : ''
  function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    if (selected) save('transfer', { target_user_id: selected, note: form.get('note').trim() || null })
  }
  return (
    <form className="transfer" onSubmit={submit}>
      <label>Transfer to
        <select required disabled={busy || !options?.length} value={selected} onChange={event => setTarget(event.target.value)}>
          <option value="" disabled>{options?.length === 0 ? 'No staff available' : 'Select a person'}</option>
          {options?.map(item => (
            <option key={item.id} value={item.id}>{item.name} ({item.id === user.id ? 'You' : title(item.role)})</option>
          ))}
        </select>
      </label>
      {!staff.data && <LoadState list={staff} />}
      <label>Internal note (optional)<textarea name="note" rows="3" maxLength={2000} /></label>
      <div className="chat-line">
        <button type="button" disabled={busy} onClick={cancel}>Cancel</button>
        <button className="chat-primary" disabled={busy || !selected}>Confirm transfer</button>
      </div>
    </form>
  )
}

export default function Conversations({ user, token, signOut }) {
  const [scope, setScope] = useState('all')
  const [inbox, setInbox] = useState('')
  const [status, setStatus] = useState('')
  const [selected, setSelected] = useState(null)
  const [panel, setPanel] = useState('list')
  const [transfer, setTransfer] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [drafts, setDrafts] = useState({})
  const connectedId = useRef(null)
  const [historyId, setHistoryId] = useState(null)
  const [names, setNames] = useState({})
  const params = new URLSearchParams({ scope })
  if (inbox) params.set('inbox_id', inbox)
  if (status) params.set('status', status)
  const inboxes = useList('/inboxes', token, signOut)
  const list = useList('/conversations?' + params, token, signOut)
  const current = list.data?.find(item => item.id === selected)
  const base = current && `/conversations/${current.id}`
  const ready = historyId === selected
  const answers = useList(base && base + '/pre-chat-answers', token, signOut)
  const messages = useList(base && base + '/messages', token, signOut, mergeHistory, ready)
  const activities = useList(base && base + '/activities', token, signOut, mergeHistory, ready)
  const needsDirectory = list.data?.some(item => item.assigned_to && item.assigned_to !== user.id) ||
    activities.data?.some(event => [event.actor_id, event.previous_agent_id, event.target_agent_id]
      .some(id => id && id !== user.id))
  const agents = useList(user.role === 'admin' && needsDirectory ? '/agents' : null, token, signOut)

  useEffect(() => {
    if (!messages.data?.length) return
    const senders = {}
    for (const item of messages.data) {
      const id = item.sender_user_id
      if (id && item.sender_name) senders[id] = item.sender_name
    }
    setNames(previous => ({ ...previous, ...senders }))
  }, [messages.data])

  const staffName = id => {
    if (!id) return 'Former staff'
    if (id === user.id) return user.name + ' (you)'
    return agents.data?.find(agent => agent.id === id)?.name || names[id] || shortId('Staff', id)
  }
  const assigned = item => item.assigned_to ? staffName(item.assigned_to) : 'Unassigned'
  const inboxName = id => inboxes.data?.find(item => item.id === id)?.name || shortId('Inbox', id)

  function updateDraft(value) {
    setDrafts(previous => {
      const next = { ...previous }
      if (value.draft) next[selected] = value
      else delete next[selected]
      return next
    })
  }

  function select(id) {
    if (id !== selected) setHistoryId(null)
    setSelected(id)
    setPanel(id ? 'chat' : 'list')
    setTransfer(false)
    setError('')
    setNotice('')
  }

  async function save(action, data) {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      const updated = await staffRequest(token, action === 'status' ? 'patch' : 'post', base + '/' + action, data)
      const excluded = (scope === 'mine' && updated.assigned_to !== user.id) ||
        (scope === 'unassigned' && updated.assigned_to) || (status && updated.status !== status)
      if (excluded) select(null)
      setTransfer(false)
      setNotice(action === 'status' ? 'Status updated.' : 'Conversation transferred.')
      list.replace(updated.id, excluded ? null : updated)
      if (!excluded && connectedId.current !== updated.id) activities.reload()
    } catch (err) {
      if (err.response?.status === 401) signOut()
      else setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className={`conversations show-${panel}`}>
      <section className="chat-list">
        <div className="chat-filters">
          <div className="chat-line">
            <h1>Conversations</h1>
            <button aria-label="Refresh conversations" title="Refresh" disabled={busy}
              onClick={() => { select(null); list.reload() }}>↻</button>
          </div>
          <div className="scopes">
            {['mine', 'unassigned', 'all'].map(value => (
              <button key={value} aria-pressed={scope === value} disabled={busy}
                onClick={() => { setScope(value); select(null) }}>{title(value)}</button>
            ))}
          </div>
          <div className="chat-line">
            <select aria-label="Inbox" value={inbox} disabled={busy} onChange={e => { setInbox(e.target.value); select(null) }}>
              <option value="">All inboxes</option>
              {inboxes.data?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
            <select aria-label="Filter status" value={status} disabled={busy} onChange={e => { setStatus(e.target.value); select(null) }}>
              <option value="">All statuses</option>
              {statuses.map(value => <option key={value} value={value}>{title(value)}</option>)}
            </select>
          </div>
          {inboxes.error && <LoadState list={inboxes} />}
          {agents.error && <LoadState list={agents} />}
          {notice && !current && <p role="status">{notice}</p>}
        </div>
        <div className="chat-rows">
          <LoadState list={list} empty="No conversations match these filters." />
          {list.data?.map(item => (
            <button key={item.id} disabled={busy} aria-current={item.id === selected} onClick={() => select(item.id)}>
              <span className="chat-line"><strong>{shortId('Visitor', item.visitor_id)}</strong>
                <time>{item.last_message_at ? timestamp(item.last_message_at) : 'No messages'}</time>
              </span>
              <span>{inboxName(item.inbox_id)}</span>
              <span className="chat-line"><span>{assigned(item)}</span><span className={'chat-status ' + item.status}>{title(item.status)}</span></span>
            </button>
          ))}
        </div>
      </section>
      {current ? <>
        <section className="chat-thread">
          <div className="chat-line thread-title">
            <button className="list-toggle" onClick={() => setPanel('list')}>← List</button>
            <div><h2>{shortId('Visitor', current.visitor_id)}</h2><p>{inboxName(current.inbox_id)}</p></div>
            <button className="details-toggle" onClick={() => setPanel('details')}>Details</button>
          </div>
          <History key={current.id} messages={messages} panel={panel} visitorId={current.visitor_id} />
          <Composer key={'composer-' + current.id} id={current.id} token={token}
            connectedId={connectedId} entry={drafts[current.id]} updateDraft={updateDraft} setHistoryId={setHistoryId}
            messages={messages} activities={activities} list={list} />
        </section>
        <div className="chat-details">
          <button className="details-toggle" onClick={() => setPanel('chat')}>← Messages</button>
          <section>
            <h3>Visitor details</h3>
            <p className="visitor-id">ID · {current.visitor_id}</p>
            <h3>Pre-chat answers</h3>
            <LoadState list={answers} empty="No pre-chat answers." />
            {answers.data?.length > 0 && (
              <dl className="pre-chat-answers" aria-label="Pre-chat answers" tabIndex={0}>
                {answers.data.map(({ label, value }) => (
                  <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
                ))}
              </dl>
            )}
          </section>
          <section>
            <h3>Conversation</h3>
            <p>Assigned to</p><strong>{assigned(current)}</strong>
            <label>Status
              <select value={current.status} disabled={busy} onChange={e => save('status', { status: e.target.value })}>
                {statuses.map(value => <option key={value} value={value}>{value === 'open' && current.status === 'resolved' ? 'Reopen' : title(value)}</option>)}
              </select>
            </label>
            {transfer ? <Transfer {...{ user, token, signOut, busy, save }} conversation={current}
              cancel={() => { setTransfer(false); setError('') }} />
              : <button className="chat-primary" disabled={busy} onClick={() => setTransfer(true)}>Transfer conversation</button>}
            {busy && <p role="status">Saving…</p>}
            {notice && <p role="status">{notice}</p>}
            {error && <p role="alert">{error}</p>}
          </section>
          <Timeline activities={activities} staffName={staffName} />
        </div>
      </> : <div className="chat-empty">
        <button className="list-toggle" onClick={() => setPanel('list')}>← List</button>
        <h2>{list.data ? 'Select a conversation' : list.error ? 'Unable to load conversations' : 'Loading conversations…'}</h2>
        <p>Message history and visitor details will appear here.</p>
      </div>}
    </div>
  )
}
