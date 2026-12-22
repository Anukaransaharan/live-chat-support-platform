import { useEffect, useState } from 'react'
import { Navigate, NavLink, Route, Routes } from 'react-router-dom'
import { getInboxes, getPresence, updatePresence } from './api'
import Management from './Management'
import './dashboard.css'
import Conversations from './Conversations'

export function Brand() {
  return (
    <div className="brand">
      <svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">
        <path fill="currentColor" d="M1 16a16 16 0 1 1 9 14L2 33l2-8q-3-4-3-9"/>
        <path d="M10 16h.1m6.9 0h.1m6.9 0h.1" stroke="white" strokeWidth="4" strokeLinecap="round"/>
      </svg>
      Live Chat
    </div>
  )
}

const icons = {
  Conversations: 'M20 14a3 3 0 0 1-3 3H9l-5 4V6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3z M8 8h8M8 12h5',
  Inboxes: 'M3 13l3-9h12l3 9v7H3z M3 13h5l2 3h4l2-3h5',
  Agents: 'M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M2 20a7 6 0 0 1 14 0M17 5a3.5 3.5 0 0 1 0 7m1 3q4 1 4 5',
  Menu: 'M3 6h18M3 12h18M3 18h18',
  Logout: 'M10 4H4v16h6M10 12h11m-5-5 5 5-5 5',
}

function Icon({ name }) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={icons[name]} />
    </svg>
  )
}

function Presence({ token, signOut }) {
  const [status, setStatus] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    getPresence(token, controller.signal).then(setStatus).catch(err => {
      if (controller.signal.aborted) return
      if (err.response?.status === 401) signOut()
      else setError('Could not load status.')
    })
    return () => controller.abort()
  }, [token, signOut])

  async function changeStatus(event) {
    setSaving(true)
    setError('')
    try {
      setStatus(await updatePresence(token, event.target.value))
    } catch (err) {
      if (err.response?.status === 401) signOut()
      else setError('Could not save status.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="presence">
      <span className={status} />
      <select aria-label="Availability" value={status} onChange={changeStatus}
        disabled={saving || (!status && !error)}>
        <option value="" disabled>Status</option>
        <option value="online">Online</option>
        <option value="busy">Busy</option>
        <option value="offline">Offline</option>
      </select>
      {error && <p role="alert">{error}</p>}
    </div>
  )
}

function AccessibleInboxes({ token, signOut }) {
  const [inboxes, setInboxes] = useState(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    getInboxes(token, controller.signal).then(setInboxes).catch(err => {
      if (controller.signal.aborted) return
      if (err.response?.status === 401) signOut()
      else setError(true)
    })
    return () => controller.abort()
  }, [token, signOut])

  if (error) return <p role="alert">Could not load your inboxes.</p>
  if (!inboxes) return <p role="status">Loading inboxes…</p>
  if (!inboxes.length) return <p>You don’t have access to any inboxes yet.</p>
  return <ul>{inboxes.map(inbox => <li key={inbox.id}>{inbox.name}</li>)}</ul>
}

export default function Dashboard({ user, token, signOut }) {
  const [open, setOpen] = useState(false)
  const admin = user.role === 'admin'
  const pages = ['Conversations', 'Inboxes']
  if (admin) pages.push('Agents')
  const path = page => `/${user.role}/${page.toLowerCase()}`

  return (
    <div className="dashboard" onKeyDown={e => { if (e.key === 'Escape') setOpen(false) }}>
      <aside>
        <Brand />
        <button className="menu" aria-label="Toggle navigation" aria-expanded={open}
          aria-controls="navigation" onClick={() => setOpen(!open)}>
          <Icon name="Menu" />
        </button>
        <nav id="navigation" className={open ? 'expanded' : ''} aria-label="Dashboard">
          {pages.map(page => (
            <NavLink key={page} to={path(page)} onClick={() => setOpen(false)}>
              <Icon name={page} />{page}
            </NavLink>
          ))}
        </nav>
      </aside>
      <header>
        {user.role === 'agent' && <Presence token={token} signOut={signOut} />}
        <div className="identity">
          <span className="avatar" aria-hidden="true">{user.name.slice(0, 1)}</span>
          <div><strong>{user.name}</strong><span>{user.role}</span></div>
        </div>
        <button onClick={signOut} aria-label="Sign out" title="Sign out">
          <Icon name="Logout" /><span>Sign out</span>
        </button>
      </header>
      <main>
        <Routes>
          {pages.map(page => (
            <Route key={page} path={path(page)} element={
              page === 'Conversations' ? (
                <Conversations user={user} token={token} signOut={signOut} />
              ) : admin ? (
                <Management key={page} page={page} token={token} signOut={signOut} />
              ) :
              <>
                <h1>{page}</h1>
                <section className="placeholder">
                  <div className="symbol"><Icon name={page} /></div>
                  <h2>Your accessible inboxes</h2>
                  <AccessibleInboxes token={token} signOut={signOut} />
                </section>
              </>
            } />
          ))}
          <Route path="*" element={<Navigate to={path('Conversations')} replace />} />
        </Routes>
      </main>
    </div>
  )
}
