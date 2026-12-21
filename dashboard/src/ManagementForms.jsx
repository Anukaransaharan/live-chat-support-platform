import { useState } from 'react'

function Memberships({ row, options, granted, loadAccess, busy, agents = false }) {
  if (agents && !options) {
    return <p role="status">{busy ? 'Loading agents…' : 'Agent assignments unavailable. Reopen to retry.'}</p>
  }
  if (!options) return (
    <button type="button" disabled={busy} onClick={loadAccess}>
      Choose inboxes
    </button>
  )
  if (!options.length) return <p>No {agents ? 'agents' : 'inboxes'} available.</p>
  return (
    <div className="memberships">
      {options.map(option => {
        const global = agents && option.all_inbox_access
        const selected = granted.has(option.id)
        const inactive = (agents ? option : row).is_active === false
        return (
          <label key={option.id}>
            <input type="checkbox" name="membership" value={option.id}
              defaultChecked={global || selected} disabled={global || (inactive && !selected)} />
            <span>{option.name} {agents && <span>({option.email})</span>}
              {global && ' · All inboxes'}{!option.is_active && ' · Inactive'}
            </span>
          </label>
        )
      })}
    </div>
  )
}

export function AgentFields({ row, ...access }) {
  const [all, setAll] = useState(row.all_inbox_access ?? false)
  return (
    <>
      <label>Email address<input type="email" name="email" autoComplete="off" required maxLength={255} defaultValue={row.email} /></label>
      {!row.id && <label>Password<input type="password" name="password" autoComplete="new-password" required minLength={4} maxLength={128} /></label>}
      <label>Maximum open chats
        <input type="number" name="max_open_chats" min={1} max={2147483647} required defaultValue={row.max_open_chats ?? 5} />
      </label>
      <fieldset>
        <legend>Inbox access</legend>
        <label><input type="checkbox" name="all_inbox_access" checked={all} disabled={access.busy}
          onChange={e => {
            setAll(e.target.checked)
            if (!e.target.checked && row.all_inbox_access && !access.options) access.loadAccess()
          }} />All current and future inboxes</label>
        <div hidden={all}>
          {row.is_active === false && <p>Activate this agent before adding inboxes.</p>}
          <Memberships row={row} {...access} />
        </div>
      </fieldset>
    </>
  )
}

export function InboxFields({ row, ...access }) {
  const [color, setColor] = useState(row.theme_color ?? '#2563EB')
  const [origins, setOrigins] = useState(row.allowed_origins?.length ? row.allowed_origins : [''])
  return (
    <>
      <label>Website URL
        <input type="url" name="website_url" required maxLength={2048} placeholder="https://example.com" defaultValue={row.website_url} />
      </label>
      <fieldset>
        <legend>Allowed origins</legend>
        <span className="hint">Include http:// or https://. Omit paths and wildcards.</span>
        {origins.map((origin, index) => (
          <div className="origin-row" key={index}>
            <input type="url" name="allowed_origins" required aria-label={`Allowed origin ${index + 1}`}
              placeholder="https://example.com" value={origin}
              onChange={event => setOrigins(origins.map((value, i) => i === index ? event.target.value : value))} />
            {origins.length > 1 && (
              <button type="button" aria-label={`Remove origin ${index + 1}`}
                onClick={() => setOrigins(origins.filter((_, i) => i !== index))}>Remove</button>
            )}
          </div>
        ))}
        <button type="button" onClick={() => setOrigins([...origins, ''])}>+ Add origin</button>
      </fieldset>
      <label>Greeting message
        <textarea name="greeting_message" rows="2" maxLength={1000} defaultValue={row.greeting_message ?? 'Hello! How can we help you?'} />
      </label>
      <div className="theme">
        <label>Widget theme
          <input name="theme_color" value={color} required pattern="#[0-9a-fA-F]{6}" maxLength={7}
            title="Enter a six-digit hex color such as #2563EB" onChange={e => setColor(e.target.value)} />
        </label>
        <input type="color" aria-label="Choose theme color" value={/^#[0-9a-f]{6}$/i.test(color) ? color : '#2563eb'}
          onChange={e => setColor(e.target.value)} />
      </div>
      <label><input type="checkbox" name="auto_assignment" defaultChecked={row.auto_assignment ?? true} />Automatic assignment</label>
      <fieldset>
        <legend>Assigned agents</legend>
        <Memberships row={row} {...access} agents />
      </fieldset>
    </>
  )
}
