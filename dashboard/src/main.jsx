import { useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { getCurrentUser } from './api'
import Login from './Login'
import Dashboard, { Brand } from './Dashboard'
import './styles.css'

const tokenKey = 'livechat.access_token'

function App() {
  const [token, setToken] = useState(() => localStorage.getItem(tokenKey))
  const [user, setUser] = useState(null)
  const [failed, setFailed] = useState(false)

  const signOut = useCallback(() => {
    localStorage.removeItem(tokenKey)
    setToken(null)
    setUser(null)
    setFailed(false)
  }, [])

  function signIn({ access_token, user }) {
    localStorage.setItem(tokenKey, access_token)
    setToken(access_token)
    setUser(user)
  }

  useEffect(() => {
    function syncSession(event) {
      if (event.key === tokenKey || event.key === null) {
        setUser(null)
        setFailed(false)
        setToken(localStorage.getItem(tokenKey))
      }
    }
    window.addEventListener('storage', syncSession)
    return () => window.removeEventListener('storage', syncSession)
  }, [])

  useEffect(() => {
    if (!token) return

    // Only use the JWT expiry for timing. The API authenticates restored sessions.
    let expiresAt
    try {
      const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
      expiresAt = JSON.parse(atob(payload)).exp * 1000
    } catch {
      signOut()
      return
    }
    if (!Number.isFinite(expiresAt) || expiresAt <= Date.now()) {
      signOut()
      return
    }

    const timer = setTimeout(signOut, expiresAt - Date.now())
    const controller = new AbortController()
    if (!user) {
      getCurrentUser(token, controller.signal)
        .then(setUser)
        .catch(error => {
          if (controller.signal.aborted) return
          if ([401, 403].includes(error.response?.status)) signOut()
          else setFailed(true)
        })
    }
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [token, user, signOut])

  if (user) {
    return <Dashboard key={user.id} user={user} token={token} signOut={signOut} />
  }

  return (
    <main className="auth">
      <Brand />
      <section>
        {failed ? (
          <>
            <h1>Can’t verify your session</h1>
            <p role="alert">Check your connection and try again.</p>
            <button onClick={() => window.location.reload()}>Try again</button>
            <button className="link" onClick={signOut}>Sign out</button>
          </>
        ) : token && !user ? (
          <p role="status">Checking your session…</p>
        ) : (
          <Routes>
            <Route path="/login" element={<Login onLogin={signIn} />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        )}
      </section>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<BrowserRouter><App /></BrowserRouter>)
