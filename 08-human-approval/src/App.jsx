import { useState } from 'react'

// Sends one message (plus the earlier conversation) to our own server, which
// runs the agent. The server streams back one JSON event per line, and we pass
// each one to onEvent as it arrives.
async function askAgent(message, history, onEvent) {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history }),
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.error ?? 'The server did not answer. Is it running?')
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = '' // the start of a line whose end hasn't arrived yet
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += value
    const lines = buffer.split('\n')
    buffer = lines.pop()
    for (const line of lines) {
      if (line) onEvent(JSON.parse(line))
    }
  }
}

// Sends the person's Allow or Deny choice back to the waiting agent thread.
async function sendApproval(id, approved) {
  const response = await fetch(`/api/approvals/${encodeURIComponent(id)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ approved }),
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const error = new Error(
      body.detail ?? body.error ?? 'Could not send your decision to the server.',
    )
    error.status = response.status
    throw error
  }
}

// Shows the exact tool name and every argument in full, so the person can
// decide with real facts instead of a vague summary.
function ApprovalCard({ approval, onDecide }) {
  const [sending, setSending] = useState(false)
  const entries = Object.entries(approval.args ?? {})

  async function decide(approved) {
    if (sending || approval.decision !== null) return
    setSending(true)
    await onDecide(approval.id, approved)
    setSending(false)
  }

  return (
    <section
      className={`approval-card ${approval.decision ?? 'pending'}`}
      aria-label={`Approval request for ${approval.name}`}
    >
      <div className="approval-header">
        <span className="approval-title">Allow {approval.name}?</span>
        {approval.decision && (
          <span className={`approval-badge ${approval.decision}`}>
            {approval.decision === 'allowed' ? 'Allowed' : 'Denied'}
          </span>
        )}
      </div>

      {entries.length > 0 && (
        <dl className="approval-args">
          {entries.map(([key, value]) => (
            <div key={key} className="approval-arg">
              <dt>{key}</dt>
              <dd>
                <pre>
                  {typeof value === 'string'
                    ? value
                    : JSON.stringify(value, null, 2)}
                </pre>
              </dd>
            </div>
          ))}
        </dl>
      )}

      {approval.error && (
        <p className="approval-error" role="alert">
          {approval.error}
        </p>
      )}

      {approval.decision === null && (
        <div className="approval-actions">
          <button
            type="button"
            className="allow-btn"
            disabled={sending}
            onClick={() => decide(true)}
          >
            Allow
          </button>
          <button
            type="button"
            className="deny-btn"
            disabled={sending}
            onClick={() => decide(false)}
          >
            Deny
          </button>
        </div>
      )}
    </section>
  )
}

export default function App() {
  const [messages, setMessages] = useState([]) // what the page shows
  const [draft, setDraft] = useState('') // what is typed in the box
  const [waiting, setWaiting] = useState(false)

  function addMessage(role, text) {
    setMessages((current) => [...current, { role, text }])
  }

  // A piece of the answer: add it to the agent's last message, or start a new one.
  function addText(text) {
    setMessages((current) => {
      const last = current.at(-1)
      if (last?.role !== 'agent') return [...current, { role: 'agent', text }]
      return [...current.slice(0, -1), { ...last, text: last.text + text }]
    })
  }

  function updateApproval(id, patch) {
    setMessages((current) =>
      current.map((item) =>
        item.role === 'approval' && item.id === id ? { ...item, ...patch } : item,
      ),
    )
  }

  function expirePendingApprovals(reason) {
    setMessages((current) =>
      current.map((item) =>
        item.role === 'approval' && item.decision === null
          ? { ...item, decision: 'denied', error: reason }
          : item,
      ),
    )
  }

  async function handleApprovalDecision(id, approved) {
    try {
      await sendApproval(id, approved)
      updateApproval(id, {
        decision: approved ? 'allowed' : 'denied',
        error: null,
      })
    } catch (error) {
      updateApproval(id, {
        ...(error.status === 404 ? { decision: 'denied' } : {}),
        error: error.message,
      })
    }
  }

  function handleEvent(event) {
    if (event.type === 'token') addText(event.text)
    if (event.type === 'tool_start') addMessage('tool', `Using ${event.name}`)
    if (event.type === 'tool_end') {
      expirePendingApprovals('No answer in time, so this action was denied.')
    }
    if (event.type === 'approval') {
      setMessages((current) => [
        ...current,
        {
          role: 'approval',
          id: event.id,
          name: event.name,
          args: event.args,
          decision: null,
          error: null,
        },
      ])
    }
    if (event.type === 'complete') {
      expirePendingApprovals('No answer in time, so this action was denied.')
      addMessage('complete', 'Completed')
    }
    if (event.type === 'error') {
      expirePendingApprovals('The request ended before this was answered.')
      addMessage('error', event.error)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const message = draft.trim()
    if (!message || waiting) return

    const history = messages.filter(
      (item) => item.role === 'user' || item.role === 'agent',
    )
    addMessage('user', message)
    setDraft('')
    setWaiting(true)
    try {
      await askAgent(message, history, handleEvent)
    } catch (error) {
      addMessage('error', error.message)
    } finally {
      setWaiting(false)
    }
  }

  const writing = messages.at(-1)?.role === 'agent'
  const pendingApproval = messages.some(
    (item) => item.role === 'approval' && item.decision === null,
  )

  return (
    <main>
      <h1>AI agent</h1>

      <div className="messages" aria-live="polite">
        {messages.length === 0 && <p className="hint">Send a message to start.</p>}
        {messages.map((message, index) =>
          message.role === 'approval' ? (
            <ApprovalCard
              key={message.id ?? index}
              approval={message}
              onDecide={handleApprovalDecision}
            />
          ) : (
            <p key={index} className={`message ${message.role}`}>
              {message.text}
            </p>
          ),
        )}
        {waiting && !writing && !pendingApproval && (
          <p className="hint">Waiting for the model…</p>
        )}
      </div>

      <form onSubmit={handleSubmit}>
        <input
          aria-label="Your message"
          placeholder="Type a message"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          autoFocus
        />
        <button disabled={waiting}>Send</button>
      </form>
    </main>
  )
}
