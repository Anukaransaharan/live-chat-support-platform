import { useEffect, useState } from 'react'
import { adminRequest, errorText } from './api'
import './prechat.css'

const types = { text: 'Text', email: 'Email', phone: 'Phone', dropdown: 'Dropdown', textarea: 'Textarea' }

function Preview({ fields, enabled }) {
  return (
    <section className="preview">
      <h2>Live preview</h2>
      {!enabled && <p>The form is hidden from visitors.</p>}
      {!fields.length && <p>Add a field to see it here.</p>}
      {fields.map(field => (
        <label key={field.id || 'draft'}>
          {field.label.trim() || 'Untitled field'}
          {field.is_required && <span className="required"> *</span>}
          {field.field_type === 'dropdown' ? (
            <select required={field.is_required} defaultValue="">
              <option value="" disabled>Select an option</option>
              {field.options.map((option, i) => <option key={i}>{option}</option>)}
            </select>
          ) : field.field_type === 'textarea' ? (
            <textarea rows="3" required={field.is_required} />
          ) : (
            <input type={field.field_type === 'phone' ? 'tel' : field.field_type} required={field.is_required} />
          )}
        </label>
      ))}
    </section>
  )
}

export default function PreChatForm({ inbox, token, signOut, updateInbox, back }) {
  const base = `/inboxes/${inbox.id}`
  const url = `${base}/fields`
  const [fields, setFields] = useState(null)
  const [draft, setDraft] = useState(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    adminRequest(token, 'get', url, undefined, controller.signal).then(setFields).catch(err => {
      if (controller.signal.aborted) return
      if ([401, 403].includes(err.response?.status)) signOut()
      else setError(errorText(err))
    })
    return () => controller.abort()
  }, [url, token, signOut, revision])

  async function run(action, success) {
    setBusy(true)
    setNotice('')
    setError('')
    try {
      if (await action() !== false) setNotice(success)
    } catch (err) {
      if ([401, 403].includes(err.response?.status)) signOut()
      else setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  function toggle() {
    const enabled = !inbox.pre_chat_enabled
    run(async () => {
      updateInbox(await adminRequest(token, 'patch', base, { pre_chat_enabled: enabled }))
    }, enabled ? 'Form enabled.' : 'Form disabled.')
  }

  function edit(field, position) {
    setError('')
    setNotice('')
    setDraft(field ? { ...field, position } : null)
  }

  function change(key, value) {
    setDraft({ ...draft, [key]: value })
    setError('')
  }

  const preview = fields?.filter(field => field.id !== draft?.id) ?? []
  if (draft) preview.splice(draft.position, 0, draft)

  async function persistOrder(ordered) {
    // Positions are saved individually. Recover the server order after a partial update.
    try {
      for (const [position, field] of ordered.entries()) {
        if (field.position !== position) {
          ordered[position] = await adminRequest(token, 'patch', `${url}/${field.id}`, { position })
        }
      }
      setFields(ordered)
    } catch (err) {
      if ([401, 403].includes(err.response?.status)) throw err
      setFields(null)
      setRevision(value => value + 1)
      setError('The order may be partially saved. Review the reloaded fields. ' + errorText(err))
      return false
    }
    return true
  }

  function move(index, offset) {
    const ordered = [...fields]
    const [field] = ordered.splice(index, 1)
    ordered.splice(index + offset, 0, field)
    run(() => persistOrder(ordered), 'Field order updated.')
  }

  function save(event) {
    event.preventDefault()
    const { id, field_type, is_required, position } = draft
    const label = draft.label.trim()
    const options = field_type === 'dropdown' ? draft.options.map(option => option.trim()) : []
    if (!label) return setError('Enter a field label.')
    if (field_type === 'dropdown' && (!options.length || options.includes(''))) {
      return setError('Enter a value for each dropdown option.')
    }
    if (new Set(options).size !== options.length) return setError('Dropdown options must be unique.')

    run(async () => {
      const data = { label, field_type, is_required, position, options }
      const saved = id
        ? await adminRequest(token, 'patch', `${url}/${id}`, data)
        : await adminRequest(token, 'post', url, data)
      preview[position] = saved
      setDraft(null)
      return persistOrder(preview)
    }, id ? 'Field updated.' : 'Field added.')
  }

  function remove(field) {
    if (!window.confirm(`Delete “${field.label}” from the pre-chat form?`)) return
    run(async () => {
      await adminRequest(token, 'delete', `${url}/${field.id}`)
      return persistOrder(fields.filter(item => item.id !== field.id))
    }, 'Field deleted.')
  }

  return (
    <div className="management prechat">
      <button className="back" disabled={busy} onClick={back}>← Inboxes</button>
      <div className="page-title">
        <div><h1>Pre-Chat Form</h1><p>{inbox.name}</p></div>
        <label>
          <input type="checkbox" checked={inbox.pre_chat_enabled} onChange={toggle} disabled={busy || !fields} />
          Enable pre-chat form
        </label>
      </div>
      {error && <p className="feedback" role="alert">{error}</p>}
      {notice && <p className="feedback" role="status">{notice}</p>}
      {!fields ? error ? (
        <button onClick={() => { setError(''); setRevision(value => value + 1) }}>Retry</button>
      ) : <p role="status">Loading fields…</p> : (
        <div className="builder">
          <section>
            <div className="page-title">
              <h2>Fields</h2>
              {!draft && <button className="primary" disabled={busy} onClick={() => edit({
                label: '', field_type: 'text', is_required: false, options: [],
              }, fields.length)}>+ Add field</button>}
            </div>
            {!fields.length && !draft && <p>No fields configured yet.</p>}
            {fields.map((field, index) => (
              <div className="field-row" key={field.id}>
                <div>
                  <strong>{index + 1}. {field.label}</strong>
                  <p>{types[field.field_type]} · {field.is_required ? 'Required' : 'Optional'}</p>
                </div>
                {!draft && <div className="actions">
                  <button aria-label={`Move ${field.label} up`} disabled={busy || index === 0} onClick={() => move(index, -1)}>↑</button>
                  <button aria-label={`Move ${field.label} down`} disabled={busy || index === fields.length - 1} onClick={() => move(index, 1)}>↓</button>
                  <button disabled={busy} onClick={() => edit(field, index)}>Edit</button>
                  <button className="danger" disabled={busy} onClick={() => remove(field)}>Delete</button>
                </div>}
              </div>
            ))}
            {draft && <form onSubmit={save}>
              <h2>{draft.id ? 'Edit field' : 'Add field'}</h2>
              <label>Label
                <input autoFocus required maxLength={150} value={draft.label} onChange={e => change('label', e.target.value)} />
              </label>
              <div className="field-settings">
                <label>Field type
                  <select value={draft.field_type} onChange={e => change('field_type', e.target.value)}>
                    {Object.entries(types).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
                  </select>
                </label>
                <label>Display order
                  <select value={draft.position} onChange={e => change('position', Number(e.target.value))}>
                    {preview.map((_, i) => <option key={i} value={i}>{i + 1}</option>)}
                  </select>
                </label>
              </div>
              {draft.field_type === 'dropdown' && (
                <label>Options (one per line)
                  <textarea rows="4" required value={draft.options.join('\n')}
                    onChange={e => change('options', e.target.value.split('\n'))} />
                </label>
              )}
              <label><input type="checkbox" checked={draft.is_required} onChange={e => change('is_required', e.target.checked)} />Required</label>
              <footer>
                <button type="button" disabled={busy} onClick={() => edit(null)}>Cancel</button>
                <button className="primary" disabled={busy}>{busy ? 'Saving…' : 'Save field'}</button>
              </footer>
            </form>}
          </section>
          <Preview fields={preview} enabled={inbox.pre_chat_enabled} />
        </div>
      )}
    </div>
  )
}
