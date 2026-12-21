import { useEffect, useRef, useState } from 'react'
import { adminRequest, errorText } from './api'
import PreChatForm from './PreChatForm'
import { AgentFields, InboxFields } from './ManagementForms'
import './management.css'

function Dialog({ title, close, busy, children }) {
  const ref = useRef(null)
  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog ref={ref} aria-labelledby="dialog-title" onCancel={event => {
      event.preventDefault()
      if (!busy) close()
    }}>
      <div className="dialog-title">
        <h2 id="dialog-title">{title}</h2>
        <button aria-label="Close" disabled={busy} onClick={close}>×</button>
      </div>
      {children}
    </dialog>
  )
}

export default function Management({ page, token, signOut }) {
  const isAgent = page === 'Agents'
  const noun = isAgent ? 'agent' : 'inbox'
  const base = isAgent ? '/agents' : '/inboxes'
  const [rows, setRows] = useState(null)
  const [formId, setFormId] = useState(null)
  const [revision, setRevision] = useState(0)
  const [modal, setModal] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [copied, setCopied] = useState(false)
  const scriptField = useRef(null)

  useEffect(() => {
    const controller = new AbortController()
    adminRequest(token, 'get', base, undefined, controller.signal).then(setRows).catch(err => {
      if (controller.signal.aborted) return
      if ([401, 403].includes(err.response?.status)) signOut()
      else setError(errorText(err))
    })
    return () => controller.abort()
  }, [base, token, signOut, revision])

  function close() {
    setModal(null)
    setError('')
  }

  async function run(action) {
    setBusy(true)
    setNotice('')
    setError('')
    try {
      await action()
    } catch (err) {
      if ([401, 403].includes(err.response?.status)) signOut()
      else setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  const request = (method, url, data) => adminRequest(token, method, url, data)

  function loadAccess(row) {
    run(async () => {
      const path = isAgent ? '/inboxes' : '/agents'
      const [options, grants] = await Promise.all([
        request('get', path),
        row.id && !row.all_inbox_access ? request('get', `${base}/${row.id}${path}`) : [],
      ])
      setModal({ type: 'edit', row, options, granted: new Set(grants.map(item => item.id)) })
    })
  }

  function updateRow(saved) {
    setRows(current => current.some(row => row.id === saved.id)
      ? current.map(row => row.id === saved.id ? saved : row)
      : [saved, ...current])
  }

  function open(type, row = {}) {
    setError('')
    setNotice('')
    setCopied(false)
    setModal({ type, row })
    if (!isAgent && type === 'edit') loadAccess(row)
  }

  async function save(event) {
    event.preventDefault()
    if (busy) return
    const form = new FormData(event.currentTarget)
    const row = modal.row
    const fields = { name: form.get('name').trim() }
    if (!fields.name) return setError('Enter a name.')
    if (isAgent) {
      fields.email = form.get('email').trim()
      fields.max_open_chats = Number(form.get('max_open_chats'))
      fields.all_inbox_access = form.has('all_inbox_access')
      if (row.all_inbox_access && !fields.all_inbox_access && !modal.options) {
        return setError('Load the inbox list before changing access.')
      }
      if (!row.id) fields.password = form.get('password')
    } else {
      fields.website_url = form.get('website_url').trim()
      fields.allowed_origins = form.getAll('allowed_origins').map(origin => origin.trim()).filter(Boolean)
      if (!fields.allowed_origins.length) return setError('Enter at least one allowed origin.')
      fields.greeting_message = form.get('greeting_message')
      fields.theme_color = form.get('theme_color')
      fields.auto_assignment = form.has('auto_assignment')
    }

    const selected = new Set(form.getAll('membership'))
    await run(async () => {
      let saved = row
      if (!row.id) {
        saved = await request('post', base, fields)
      } else {
        const changes = Object.fromEntries(Object.entries(fields).filter(
          ([key, value]) => JSON.stringify(value) !== JSON.stringify(row[key])
        ))
        if (Object.keys(changes).length) saved = await request('patch', `${base}/${row.id}`, changes)
      }
      updateRow(saved)
      try {
        if (modal.options && !fields.all_inbox_access) {
          let granted = modal.granted
          // Before global access is removed, the API returns every inbox.
          if (isAgent && row.all_inbox_access) {
            const explicit = await request('get', `/agents/${row.id}/inboxes`)
            granted = new Set(explicit.map(item => item.id))
          }
          for (const option of modal.options) {
            if (!isAgent && option.all_inbox_access) continue
            const add = selected.has(option.id)
            if (add === granted.has(option.id)) continue
            const inboxId = isAgent ? option.id : saved.id
            const userId = isAgent ? saved.id : option.id
            const url = `/inboxes/${inboxId}/agents`
            if (add) await request('post', url, { user_id: userId })
            else await request('delete', `${url}/${userId}`)
          }
        }
        setNotice(`${saved.name} ${row.id ? 'updated' : 'created'}.`)
      } catch (err) {
        setNotice(`${saved.name} was saved. Some access changes failed. Edit again to review.`)
        throw err
      } finally {
        setModal(null)
      }
    })
  }

  function change(row, remove = false) {
    run(async () => {
      if (remove) {
        await request('delete', `${base}/${row.id}`)
        setRows(current => current.filter(item => item.id !== row.id))
        setNotice(`${row.name} deleted.`)
        close()
      } else {
        const saved = await request('patch', `${base}/${row.id}/status`, { is_active: !row.is_active })
        updateRow(saved)
        setNotice(`${row.name} is now ${row.is_active ? 'inactive' : 'active'}.`)
      }
    })
  }

  function snippet(row) {
    open('script', row)
    run(async () => {
      const data = await request('get', `/inboxes/${row.id}/snippet`)
      setModal({ type: 'script', row, script: data.snippet })
    })
  }

  if (formId) {
    return <PreChatForm inbox={rows.find(row => row.id === formId)} token={token}
      signOut={signOut} updateInbox={updateRow} back={() => setFormId(null)} />
  }

  const alert = error && <p className="feedback" role="alert">{error}</p>
  return (
    <div className="management">
      <div className="page-title">
        <h1>{page}</h1>
        <button className="primary" disabled={!rows || busy} onClick={() => open('edit')}>+ Add {noun}</button>
      </div>
      {notice && <p className="feedback" role="status">{notice}</p>}
      {!modal && alert}
      {!rows ? error ? (
        <button onClick={() => { setError(''); setRevision(value => value + 1) }}>Retry</button>
      ) : <p role="status">Loading {page.toLowerCase()}…</p> : !rows.length ? (
        <section className="placeholder">
          <h2>No {page.toLowerCase()} yet</h2>
          <p>Use Add {noun} to get started.</p>
        </section>
      ) : (
        <div className="table-wrap">
          <table aria-label={page}>
            <thead><tr>
              <th>Name</th><th>{isAgent ? 'Email' : 'Website URL'}</th><th>Status</th>
              {isAgent ? <><th>Inbox access</th><th>Max open chats</th></> : <th>Auto assignment</th>}
              <th>Actions</th>
            </tr></thead>
            <tbody>{rows.map(row => (
              <tr key={row.id}>
                <th scope="row">{row.name}</th>
                <td>{isAgent ? row.email : row.website_url}</td>
                <td><span className={row.is_active ? 'badge enabled' : 'badge'}>{row.is_active ? 'Active' : 'Inactive'}</span></td>
                {isAgent ? <>
                  <td data-label="Inbox access">{row.all_inbox_access ? 'All inboxes' : 'Restricted'}</td>
                  <td data-label="Max open chats">{row.max_open_chats}</td>
                </> : <td data-label="Auto assignment">{row.auto_assignment ? 'On' : 'Off'}</td>}
                <td><div className="actions">
                  <button disabled={busy} onClick={() => open('edit', row)}>Edit</button>
                  <button disabled={busy} onClick={() => change(row)}>
                    {isAgent ? (row.is_active ? 'Deactivate' : 'Activate') : (row.is_active ? 'Disable' : 'Enable')}
                  </button>
                  {isAgent
                    ? <button disabled={busy} className="danger" onClick={() => open('delete', row)}>Delete</button>
                    : <>
                      <button disabled={busy} onClick={() => {
                        setNotice('')
                        setError('')
                        setFormId(row.id)
                      }}>Pre-Chat Form</button>
                      <button disabled={busy} onClick={() => snippet(row)}>Script</button>
                    </>}
                </div></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      {modal && <Dialog close={close} busy={busy} title={
        modal.type === 'script' ? 'Widget integration' : modal.type === 'delete' ? 'Delete agent?' :
          (modal.row.id ? 'Edit ' : 'Add ') + noun
      }>
        {modal.type === 'edit' ? (
          <form onSubmit={save}>
            <label>Name<input name="name" required maxLength={150} defaultValue={modal.row.name} /></label>
            {isAgent
              ? <AgentFields {...modal} loadAccess={() => loadAccess(modal.row)} busy={busy} />
              : <InboxFields {...modal} busy={busy} />}
            {alert}
            <footer>
              <button type="button" onClick={close} disabled={busy}>Cancel</button>
              <button className="primary" disabled={busy}>{busy && modal.options ? 'Saving…' : 'Save'}</button>
            </footer>
          </form>
        ) : modal.type === 'delete' ? (
          <>
            <p>Delete <strong>{modal.row.name}</strong> ({modal.row.email})? This cannot be undone.</p>
            {alert}
            <footer>
              <button disabled={busy} onClick={close}>Cancel</button>
              <button disabled={busy} className="remove" onClick={() => change(modal.row, true)}>Delete agent</button>
            </footer>
          </>
        ) : (
          <>
            <p>{modal.row.name}</p>
            {modal.script ? <>
              <textarea ref={scriptField} aria-label="Widget script" readOnly rows="5" value={modal.script} onFocus={e => e.target.select()} />
              <button className="primary" onClick={async () => {
                try {
                  await navigator.clipboard.writeText(modal.script)
                  setCopied(true)
                  setError('')
                } catch {
                  scriptField.current?.select()
                  setError('Clipboard access is unavailable. Copy the selected script manually.')
                }
              }}>{copied ? 'Copied' : 'Copy script'}</button>
            </> : busy && <p role="status">Loading script…</p>}
            {alert}
          </>
        )}
      </Dialog>}
    </div>
  )
}
