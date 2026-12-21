import { useState } from 'react'
import { login } from './api'

export default function Login({ onLogin }) {
  const [visible, setVisible] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      onLogin(await login(form.get('email').trim(), form.get('password')))
    } catch (err) {
      const status = err.response?.status
      if (status === 401) setError('Incorrect email or password.')
      else if (status === 422) setError('Check your email address and password.')
      else setError('Unable to sign in. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <small>Staff dashboard</small>
      <h1>Sign in</h1>
      <p>Use your staff account to access Live Chat.</p>
      <label htmlFor="email">Email address</label>
      <input id="email" name="email" type="email" autoComplete="username" required placeholder="you@company.com" />
      <label htmlFor="password">Password</label>
      <div className="password">
        <input id="password" name="password" type={visible ? 'text' : 'password'} autoComplete="current-password" required maxLength={128} placeholder="Enter your password" />
        <button className="link" type="button" onClick={() => setVisible(!visible)}
          aria-label={visible ? 'Hide password' : 'Show password'}>
          {visible ? 'Hide' : 'Show'}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
    </form>
  )
}
