(() => {
  'use strict'
  const script = document.currentScript
  const { widgetKey: key, apiUrl } = script.dataset
  const scriptUrl = new URL(script.src)
  const local = ['localhost', '127.0.0.1'].includes(scriptUrl.hostname)
  const base = new URL(apiUrl || (local ? 'http://localhost:8080' : '/'), scriptUrl).href.replace(/\/+$/, '').replace(/\/api\/v1$/, '') + '/api/v1'
  const storageKey = 'live-chat:' + base + ':' + key
  const host = document.createElement('div')
  const root = host.attachShadow({ mode: 'open' })
  root.innerHTML = `
    <style>
      :host { all:initial; position:fixed; z-index:2147483646; right:max(16px,env(safe-area-inset-right));
        bottom:max(16px,env(safe-area-inset-bottom)); font:14px/1.45 system-ui,sans-serif;
        color:#17243a; --accent:#2563eb; --ink:white; color-scheme:light }
      * { box-sizing:border-box }
      [hidden] { display:none!important }
      button,input,select,textarea { font:inherit; color:inherit; border:0 }
      button { cursor:pointer; background:var(--accent); color:var(--ink); border-radius:12px;
        padding:11px 16px; font-weight:600; display:grid; place-items:center }
      button:hover { filter:brightness(.94) }
      button:disabled { opacity:.5; cursor:default }
      svg { width:24px; height:24px; fill:none; stroke:currentColor; stroke-width:1.8; stroke-linejoin:round }
      #launch { width:56px; height:56px; border-radius:50%; box-shadow:0 5px 20px #12244338 }
      section { display:flex; flex-direction:column; width:min(364px,calc(100vw - 32px));
        height:min(536px,calc(100vh - 32px)); max-height:calc(100dvh - 32px - env(safe-area-inset-bottom));
        background:white; border-radius:20px; overflow:hidden; box-shadow:0 12px 50px #12244330,0 0 0 1px #12244312 }
      header { display:flex; align-items:center; gap:12px; padding:16px; background:var(--accent); color:var(--ink) }
      header div { flex:1; min-width:0 }
      strong { display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:16px }
      #minimize { padding:8px; background:#80808033 }
      small { display:block; font-size:12px }
      main { flex:1; overflow:auto; overscroll-behavior:contain; padding:16px; background:#f5f7fb; overflow-wrap:anywhere }
      p { margin:0; white-space:pre-wrap }
      #greeting, article p { background:white; border-radius:14px 14px 14px 4px; padding:11px 14px; box-shadow:0 1px 3px #17243a0c }
      #greeting:empty { display:none }
      article { width:fit-content; max-width:88%; margin-top:14px }
      article small { color:#55647a; margin:0 3px 4px }
      .mine { margin-left:auto }
      .mine small { text-align:right }
      .mine p { border-radius:14px 14px 4px 14px; background:var(--accent); color:var(--ink) }
      label { display:block; font-weight:600; margin:14px 0 }
      input,select,textarea { width:100%; padding:10px; margin-top:5px; border:1px solid #cfd8e5;
        border-radius:10px; background:white; font-weight:400; resize:vertical; display:block }
      :focus-visible { outline:2px solid currentColor; outline-offset:2px }
      #start button { width:100% }
      #closed { padding:14px; text-align:center; border-top:1px solid #edf0f6; color:#55647a }
      #closed button { width:100%; margin-top:10px }
      #write { display:flex; align-items:center; gap:8px; padding:12px; border-top:1px solid #edf0f6 }
      #write textarea { margin:0; resize:none; border:0; min-width:0 }
      #write button { padding:10px }
      aside { display:flex; align-items:center; gap:8px; padding:10px 14px; color:#982b25; font-size:13px; overflow-wrap:anywhere }
      aside button { margin-left:auto; padding:7px 10px; flex:none }
      @media(max-width:600px) { input,select,textarea { font-size:16px } }
    </style>
    <button id="launch" aria-label="Open chat" aria-controls="panel" aria-expanded="false">
      <svg viewBox="0 0 24 24"><path d="M5 18a9 9 0 1 1 4 2L3 22zM8 10h8M8 14h5"/></svg>
    </button>
    <section id="panel" aria-label="Chat" hidden>
      <header><div><strong>Chat</strong><small role="status">Loading…</small></div>
        <button id="minimize" aria-label="Minimize chat"><svg viewBox="0 0 24 24"><path d="M5 12h14"/></svg></button>
      </header>
      <main><p id="greeting"></p><form id="start" hidden></form><div role="log" aria-label="Messages"></div></main>
      <aside role="alert" hidden><span></span><button type="button">Retry</button></aside>
      <div id="closed" hidden>
        <small role="status">This conversation is closed.</small>
        <button type="button">New conversation</button>
      </div>
      <form id="write" hidden>
        <textarea aria-label="Message" placeholder="Write a message…" rows="2" maxlength="5000"></textarea>
        <button aria-label="Send message" disabled><svg viewBox="0 0 24 24"><path d="M3 3l19 9-19 9 3-9zM6 12h15"/></svg></button>
      </form>
    </section>`
  const $ = selector => root.querySelector(selector)
  const panel = $('section'), launch = $('#launch'), status = $('small'), main = $('main')
  const form = $('#start'), log = $('[role=log]'), write = $('#write'), input = $('#write textarea')
  const closed = $('#closed')
  const notice = $('aside'), retry = $('aside button')
  let config, session, socket, pending, reconnectTimer, sendTimer
  let connected = false
  let attempts = 0
  const messages = new Set()

  function toggle(open) {
    panel.hidden = !open
    launch.hidden = open
    launch.setAttribute('aria-expanded', String(open))
    if (open) main.scrollTop = main.scrollHeight
    const target = open ? $('#minimize') : launch
    target.focus()
  }
  launch.onclick = () => toggle(true)
  $('#minimize').onclick = () => toggle(false)
  panel.onkeydown = e => { if (e.key === 'Escape') toggle(false) }

  function alertUser(text, action) {
    notice.hidden = !text
    $('aside span').textContent = text || ''
    retry.hidden = !action
    retry.onclick = action || null
  }

  async function request(path, method = 'GET', body) {
    const headers = {}
    if (session) headers.Authorization = 'Bearer ' + session.token
    if (body) headers['Content-Type'] = 'application/json'
    const response = await fetch(base + '/widget' + path, {
      method, headers, body: JSON.stringify(body), credentials: 'omit', cache: 'no-store',
      signal: AbortSignal.timeout(15000),
    })
    const data = await response.json()
    if (!response.ok) {
      const reason = typeof data.detail === 'string' ? data.detail : 'Chat request failed.'
      throw Object.assign(new Error(reason), { status: response.status })
    }
    return data
  }

  function save(value) {
    session = value
    try {
      if (value) localStorage.setItem(storageKey, JSON.stringify(value))
      else localStorage.removeItem(storageKey)
    } catch { /* Continue in memory if storage is blocked. */ }
  }

  function failed(error, again) {
    if (error.status === 401 || (session && [403, 404].includes(error.status))) {
      disconnect()
      save(null)
      attempts = 0
      messages.clear()
      log.replaceChildren()
      pending = null
      input.value = ''
      write.hidden = true
      closed.hidden = true
      status.textContent = 'Session ended'
      alertUser('Please start a new chat.', load)
      return
    }
    status.textContent = 'Chat unavailable'
    alertUser(error.status ? error.message : 'Cannot reach chat. Check your connection.', again)
  }

  async function load() {
    alertUser()
    status.textContent = 'Loading…'
    if (!key || !/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(key)) {
      status.textContent = 'Chat unavailable'
      return alertUser('Invalid widget key.')
    }
    try {
      config = await request('/config/' + key)
      $('strong').textContent = config.name
      $('#greeting').textContent = config.greeting_message
      const color = config.theme_color
      if (/^#[a-f0-9]{6}$/i.test(color)) {
        const [r, g, b] = color.slice(1).match(/../g).map(hex => parseInt(hex, 16) / 255)
        host.style.setProperty('--accent', color)
        host.style.setProperty('--ink', .213*r**2.2 + .715*g**2.2 + .072*b**2.2 > .18 ? '#101827' : 'white')
      }
      try {
        const saved = JSON.parse(localStorage.getItem(storageKey))
        if (saved?.token && Date.parse(saved.expires) > Date.now()) session = saved
        else save(null)
      } catch { save(null) }
      if (session) return start()
      status.textContent = 'Welcome'
      form.replaceChildren()
      if (config.pre_chat_enabled) {
        for (const field of config.fields.sort((a, b) => a.position - b.position)) {
          const label = document.createElement('label')
          label.textContent = field.label + (field.is_required ? ' *' : '')
          const type = field.field_type
          const control = document.createElement(type === 'dropdown' ? 'select' : type === 'textarea' ? 'textarea' : 'input')
          control.dataset.label = field.label
          control.required = field.is_required
          if (type === 'dropdown') {
            control.add(new Option('Choose an option', ''))
            for (const option of field.options) control.add(new Option(option, option))
          } else {
            if (type !== 'textarea') control.type = type === 'phone' ? 'tel' : type
            if (type === 'phone') {
              control.maxLength = 20
            }
            if (type === 'email') control.maxLength = 255
            if (/^(full )?name$/i.test(field.label)) control.maxLength = 150
          }
          control.oninput = () => control.setCustomValidity('')
          label.append(control)
          form.append(label)
        }
      }
      const button = document.createElement('button')
      button.textContent = 'Start chat'
      form.append(button)
      form.hidden = false
    } catch (error) { failed(error, load) }
  }

  form.onsubmit = event => {
    event.preventDefault()
    const answers = Object.create(null)
    for (const field of form.querySelectorAll('input,textarea,select')) {
      const value = field.value.trim()
      if (field.required && !value) field.setCustomValidity('Please fill in this field.')
      if (field.type === 'tel' && value && (!/^\+?[\d() .-]+$/.test(value) || value.replace(/\D/g, '').length < 7)) {
        field.setCustomValidity('Enter a phone number.')
      }
      if (!field.reportValidity()) return
      if (value) answers[field.dataset.label] = value
    }
    start(answers)
  }

  async function start(answers, fresh = false) {
    form.hidden = true
    alertUser()
    status.textContent = 'Starting chat…'
    try {
      if (!session) {
        const data = await request('/sessions', 'POST', { widget_key: key, answers })
        save({ token: data.access_token, expires: data.expires_at })
      }
      if (!session.id) {
        // Recover a conversation if a previous create response was lost.
        const existing = answers || fresh ? [] : await request('/conversations')
        const conversation = existing.find(chat => chat.status !== 'resolved') || await request('/conversations', 'POST')
        save({ ...session, id: conversation.id })
      }
      form.replaceChildren()
      connect()
    } catch (error) {
      form.hidden = !!session
      failed(error, session ? () => start() : null)
    }
  }

  function showStatus(value) {
    const resolved = value === 'resolved'
    closed.hidden = !resolved
    write.hidden = resolved
    if (resolved) {
      pending = null
      input.value = ''
      stopSending()
      if (connected || retry.onclick === send) alertUser()
    }
    if (connected) status.textContent = resolved ? 'Closed' : 'Connected'
  }

  $('#closed button').onclick = () => {
    disconnect()
    save({ token: session.token, expires: session.expires })
    closed.hidden = true
    messages.clear()
    log.replaceChildren()
    attempts = 0
    start(undefined, true)
  }

  function controls() {
    input.readOnly = !!sendTimer
    $('#write button').disabled = !connected || socket?.readyState !== WebSocket.OPEN || !!sendTimer || !input.value.trim()
  }

  function stopSending() {
    clearTimeout(sendTimer)
    sendTimer = null
    controls()
  }

  function render(rows) {
    const follow = !messages.size || main.scrollHeight - main.scrollTop - main.clientHeight < 60
    for (const row of rows) {
      if (row?.conversation_id !== session.id || !['staff', 'visitor'].includes(row.sender_type) ||
          typeof row.id !== 'string' || typeof row.sender_name !== 'string' ||
          typeof row.content !== 'string' || !Number.isFinite(Date.parse(row.created_at))) continue
      if (pending && row.sender_type === 'visitor' && row.client_message_id === pending.client_message_id) {
        pending = null
        input.value = ''
        stopSending()
        alertUser()
      }
      if (messages.has(row.id)) continue
      const article = document.createElement('article')
      if (row.sender_type === 'visitor') article.className = 'mine'
      const meta = document.createElement('small')
      meta.textContent = (row.sender_type === 'visitor' ? 'You' : row.sender_name) + ' · ' + new Date(row.created_at).toLocaleString(undefined, {
        month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
      })
      const text = document.createElement('p')
      text.textContent = row.content
      article.append(meta, text)
      article.dataset.time = Date.parse(row.created_at)
      let next = null
      let previous = log.lastElementChild
      while (previous && Number(previous.dataset.time) > Number(article.dataset.time)) {
        next = previous
        previous = previous.previousElementSibling
      }
      log.insertBefore(article, next)
      messages.add(row.id)
    }
    if (follow) main.scrollTop = main.scrollHeight
  }

  function disconnect() {
    connected = false
    clearTimeout(reconnectTimer)
    if (socket) {
      socket.onopen = socket.onmessage = socket.onclose = null
      socket.close()
      socket = null
    }
    stopSending()
  }

  function connect() {
    disconnect()
    alertUser()
    status.textContent = attempts ? 'Reconnecting…' : 'Connecting…'
    const url = new URL(base + '/ws/conversations/' + encodeURIComponent(session.id))
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
    url.searchParams.set('token', session.token)
    let ws
    try { ws = new WebSocket(url) } catch {
      status.textContent = 'Disconnected'
      return alertUser('Unable to connect.', connect)
    }
    socket = ws
    let liveStatus
    async function history() {
      try {
        const [rows, conversations] = await Promise.all([
          request('/conversations/' + encodeURIComponent(session.id) + '/messages'),
          request('/conversations'),
        ])
        if (socket !== ws) return
        render(rows)
        connected = ws.readyState === WebSocket.OPEN
        showStatus(liveStatus || conversations.find(chat => chat.id === session.id)?.status)
        if (connected) {
          attempts = 0
          if (pending && !sendTimer) alertUser('Delivery unconfirmed.', send)
          controls()
        }
      } catch (error) {
        if (socket !== ws) return
        if (!error.status && attempts < 5) {
          if (ws.readyState === WebSocket.OPEN) ws.close()
          return
        }
        disconnect()
        failed(error, connect)
      }
    }
    ws.onopen = history
    ws.onmessage = event => {
      let frame
      try { frame = JSON.parse(event.data) } catch { return }
      if (frame?.event === 'conversation_status' && frame.data?.conversation_id === session.id) {
        liveStatus = frame.data.status
        showStatus(liveStatus)
        controls()
      }
      if (frame?.event === 'new_message' || frame?.event === 'message_saved') render([frame.data])
      if (frame?.event === 'error' && pending) {
        if (frame.message === 'This conversation is closed.') return showStatus('resolved')
        stopSending()
        alertUser(typeof frame.message === 'string' ? frame.message : 'Unable to send.', send)
      }
    }
    ws.onclose = event => {
      connected = false
      stopSending()
      status.textContent = 'Disconnected'
      if (event.code === 1008 || attempts >= 5) {
        alertUser('Unable to connect.', () => { attempts = 0; connect() })
        history()
        return
      }
      if (!attempts && !messages.size) history()
      reconnectTimer = setTimeout(connect, 1000 * 2 ** attempts)
      attempts++
    }
  }

  function send() {
    if (write.hidden || !connected || sendTimer || !input.value.trim() || socket?.readyState !== WebSocket.OPEN) return
    pending ||= { event:'send_message', content:input.value.trim(), client_message_id:crypto.randomUUID() }
    alertUser()
    try {
      socket.send(JSON.stringify(pending))
      sendTimer = setTimeout(() => socket.close(), 15000)
      controls()
      main.scrollTop = main.scrollHeight
    } catch {
      alertUser('Unable to send.', send)
    }
  }
  write.onsubmit = event => { event.preventDefault(); send() }
  input.oninput = () => {
    if (pending) {
      pending = null
      if (retry.onclick === send) alertUser()
    }
    controls()
  }
  input.onkeydown = event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
      event.preventDefault()
      send()
    }
  }
  window.addEventListener('pagehide', disconnect)
  window.addEventListener('pageshow', event => {
    if (event.persisted && session?.id) connect()
  })

  function mount() {
    document.body.append(host)
    load()
  }
  if (document.body) mount()
  else document.addEventListener('DOMContentLoaded', mount, { once:true })
})()
