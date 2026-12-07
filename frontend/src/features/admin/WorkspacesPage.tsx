import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router'
import { useAuth } from '../../auth/useAuth'
import { createWorkspace, listWorkspaces, updateWorkspace } from '../../services/platformApi'
import type { NewWorkspace, Workspace } from '../../types/platform'
import { Notice, PageHeader } from './ui'
import { errorText, formatDate, useResource } from './utils'

const EMPTY: NewWorkspace = { name: '', admin_name: '', admin_email: '', admin_password: '' }

function CreateWorkspaceForm({ onCreated }: { onCreated: (ws: Workspace, adminEmail: string) => void }) {
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const body = { ...form, name: form.name.trim(), admin_name: form.admin_name.trim(), admin_email: form.admin_email.trim() }
      const ws = await createWorkspace(body)
      setForm(EMPTY)
      onCreated(ws, body.admin_email)
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  const field = (key: keyof NewWorkspace, label: string, type = 'text', extra = {}) => (
    <label className="grid gap-1 text-xs text-graphite">
      {label}
      <input
        className="input"
        type={type}
        required
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        {...extra}
      />
    </label>
  )

  return (
    <form onSubmit={submit} className="mb-6 rounded-2xl border border-rule bg-panel p-5">
      <h2 className="text-sm font-semibold">Add a company</h2>
      <p className="mt-1 text-xs text-graphite">
        The company gets its own private workspace: its own documents, users, chats and audit log. Its first admin can then add everyone else.
      </p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {field('name', 'Company name', 'text', { maxLength: 80 })}
        {field('admin_name', 'First admin’s name')}
        {field('admin_email', 'First admin’s email', 'email', { autoComplete: 'off' })}
        {field('admin_password', 'Temporary password (10+ characters)', 'password', {
          minLength: 10,
          autoComplete: 'new-password',
        })}
      </div>
      {error && (
        <div className="mt-3">
          <Notice kind="error">{error}</Notice>
        </div>
      )}
      <div className="mt-4 flex justify-end">
        <button type="submit" className="btn-primary" disabled={busy || form.admin_password.length < 10}>
          {busy ? 'Creating…' : 'Create company'}
        </button>
      </div>
    </form>
  )
}

function RenameCell({ ws, onSave }: { ws: Workspace; onSave: (name: string) => Promise<boolean> }) {
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(ws.name)

  if (!editing) {
    return (
      <button type="button" className="text-left" onClick={() => setEditing(true)} title="Rename">
        <span className="block font-medium hover:underline">{ws.name}</span>
        <span className="block text-xs text-graphite">{ws.slug}</span>
      </button>
    )
  }
  return (
    <form
      className="flex gap-2"
      onSubmit={async (e) => {
        e.preventDefault()
        if (await onSave(name.trim())) setEditing(false)
      }}
    >
      <input
        className="input !h-8 !text-xs"
        aria-label={`New name for ${ws.name}`}
        value={name}
        required
        maxLength={80}
        autoFocus
        onChange={(e) => setName(e.target.value)}
      />
      <button type="submit" className="btn-primary !py-1 !text-xs">
        Save
      </button>
      <button
        type="button"
        className="btn-ghost !py-1 !text-xs"
        onClick={() => {
          setName(ws.name)
          setEditing(false)
        }}
      >
        Cancel
      </button>
    </form>
  )
}

export function WorkspacesPage() {
  const { user } = useAuth()
  // Check first, so non-owners never even ask the server for the list.
  return user?.is_platform_owner ? <Companies /> : <Navigate to="/admin" replace />
}

function Companies() {
  const { user: me } = useAuth()
  const [showForm, setShowForm] = useState(false)
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null)
  const [confirmId, setConfirmId] = useState<string | null>(null)
  const { data, error, loading, reload } = useResource(listWorkspaces)

  async function change(ws: Workspace, body: Partial<Pick<Workspace, 'name' | 'is_active'>>, success: string) {
    setMessage(null)
    try {
      await updateWorkspace(ws.id, body)
      setMessage({ kind: 'success', text: success })
      reload()
      return true
    } catch (err) {
      setMessage({ kind: 'error', text: errorText(err) })
      return false
    } finally {
      setConfirmId(null)
    }
  }

  return (
    <>
      <PageHeader
        title="Companies"
        description="Every customer company has its own walled-off workspace. Only you, the platform owner, see this page."
        actions={
          <button type="button" className="btn-primary" onClick={() => setShowForm((v) => !v)}>
            {showForm ? 'Close' : 'Add company'}
          </button>
        }
      />
      {showForm && (
        <CreateWorkspaceForm
          onCreated={(ws, email) => {
            setShowForm(false)
            setMessage({ kind: 'success', text: `Created ${ws.name}. ${email} can now sign in as its admin.` })
            reload()
          }}
        />
      )}

      {message && (
        <div className="mb-4">
          <Notice kind={message.kind}>{message.text}</Notice>
        </div>
      )}
      {error && <Notice kind="error">{error}</Notice>}
      {loading && <p className="text-sm text-graphite">Loading…</p>}

      {data && (
        <div className="overflow-x-auto rounded-2xl border border-rule bg-panel">
          <table className="data-table">
            <thead>
              <tr>
                <th>Company</th>
                <th>Status</th>
                <th>Users</th>
                <th>Documents</th>
                <th>Created</th>
                <th>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {data.map((ws) => {
                const isMine = ws.id === me?.workspace_id
                return (
                  <tr key={ws.id}>
                    <td>
                      <RenameCell key={ws.name} ws={ws} onSave={(name) => change(ws, { name }, `Renamed to ${name}.`)} />
                      {isMine && <span className="text-xs text-graphite">(your workspace)</span>}
                    </td>
                    <td>
                      <span className={`text-xs font-medium ${ws.is_active ? 'text-pine' : 'text-signal'}`}>
                        {ws.is_active ? '✓ Active' : '– Suspended'}
                      </span>
                    </td>
                    <td className="whitespace-nowrap text-graphite">
                      {ws.user_count} <span className="text-xs">({ws.admin_count} admin{ws.admin_count === 1 ? '' : 's'})</span>
                    </td>
                    <td className="text-graphite">{ws.document_count}</td>
                    <td className="whitespace-nowrap text-graphite">{formatDate(ws.created_at)}</td>
                    <td className="text-right whitespace-nowrap">
                      {isMine ? null : confirmId === ws.id ? (
                        <span className="inline-flex gap-2">
                          <button
                            type="button"
                            className="btn-danger !py-1 !text-xs"
                            onClick={() => void change(ws, { is_active: false }, `${ws.name} is suspended. Its people are signed out and can't sign in.`)}
                          >
                            Suspend
                          </button>
                          <button type="button" className="btn-ghost !py-1 !text-xs" onClick={() => setConfirmId(null)}>
                            Cancel
                          </button>
                        </span>
                      ) : ws.is_active ? (
                        <button type="button" className="btn-ghost !py-1 !text-xs" onClick={() => setConfirmId(ws.id)}>
                          Suspend
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="btn-ghost !py-1 !text-xs"
                          onClick={() => void change(ws, { is_active: true }, `${ws.name} is active again.`)}
                        >
                          Reactivate
                        </button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
