import { useCallback, useState, type FormEvent } from 'react'
import { useAuth } from '../../auth/useAuth'
import { createUser, listUsers, updateUser } from '../../services/adminApi'
import type { Role, User } from '../../types/auth'
import { Notice, PageHeader, Pagination } from './ui'
import { errorText, formatDate, useDebounced, useResource } from './utils'

function CreateUserForm({ onCreated }: { onCreated: (user: User) => void }) {
  const [form, setForm] = useState({ name: '', email: '', password: '', role: 'EMPLOYEE' as Role })
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const user = await createUser({ ...form, name: form.name.trim(), email: form.email.trim() })
      setForm({ name: '', email: '', password: '', role: 'EMPLOYEE' })
      onCreated(user)
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  const field = (key: 'name' | 'email' | 'password', label: string, type = 'text', extra = {}) => (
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
      <h2 className="text-sm font-semibold">Create an account</h2>
      <p className="mt-1 text-xs text-graphite">
        There is no public sign-up. Share the email and password with the person through a safe channel; they can then sign in.
      </p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {field('name', 'Full name')}
        {field('email', 'Work email', 'email', { autoComplete: 'off' })}
        {field('password', 'Temporary password (10+ characters)', 'password', { minLength: 10, autoComplete: 'new-password' })}
        <label className="grid gap-1 text-xs text-graphite">
          Role
          <select className="input" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as Role })}>
            <option value="EMPLOYEE">Employee</option>
            <option value="ADMIN">Admin</option>
          </select>
        </label>
      </div>
      {error && (
        <div className="mt-3">
          <Notice kind="error">{error}</Notice>
        </div>
      )}
      <div className="mt-4 flex justify-end">
        <button type="submit" className="btn-primary" disabled={busy || form.password.length < 10}>
          {busy ? 'Creating…' : 'Create account'}
        </button>
      </div>
    </form>
  )
}

export function UsersPage() {
  const { user: me } = useAuth()
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [page, setPage] = useState(1)
  const [showForm, setShowForm] = useState(false)
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null)
  const [confirmId, setConfirmId] = useState<string | null>(null)
  const term = useDebounced(search)

  const load = useCallback(() => listUsers({ page, search: term, role }), [page, term, role])
  const { data, error, loading, reload } = useResource(load)

  async function change(user: User, body: Partial<Pick<User, 'role' | 'is_active'>>, success: string) {
    setMessage(null)
    try {
      await updateUser(user.id, body)
      setMessage({ kind: 'success', text: success })
      reload()
    } catch (err) {
      setMessage({ kind: 'error', text: errorText(err) })
    } finally {
      setConfirmId(null)
    }
  }

  return (
    <>
      <PageHeader
        title="Users"
        description="Admins manage documents, users and settings. Employees can only chat and see their own history."
        actions={
          <button type="button" className="btn-primary" onClick={() => setShowForm((v) => !v)}>
            {showForm ? 'Close' : 'Create account'}
          </button>
        }
      />
      {showForm && (
        <CreateUserForm
          onCreated={(u) => {
            setShowForm(false)
            setMessage({ kind: 'success', text: `Created ${u.email} as ${u.role === 'ADMIN' ? 'an admin' : 'an employee'}.` })
            reload()
          }}
        />
      )}

      <div className="mb-4 flex flex-wrap gap-3">
        <input
          type="search"
          className="input w-full max-w-xs"
          placeholder="Search by name or email"
          aria-label="Search users"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
        />
        <select
          className="input"
          aria-label="Filter by role"
          value={role}
          onChange={(e) => {
            setRole(e.target.value)
            setPage(1)
          }}
        >
          <option value="">All roles</option>
          <option value="ADMIN">Admins</option>
          <option value="EMPLOYEE">Employees</option>
        </select>
      </div>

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
                <th>Name</th>
                <th>Role</th>
                <th>Status</th>
                <th>Last sign-in</th>
                <th>Created</th>
                <th>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((u) => {
                const isMe = u.id === me?.id
                return (
                  <tr key={u.id}>
                    <td>
                      <span className="block font-medium">
                        {u.name}
                        {isMe && <span className="ml-2 text-xs text-graphite">(you)</span>}
                      </span>
                      <span className="block text-xs text-graphite">{u.email}</span>
                    </td>
                    <td>
                      <select
                        className="input !h-8 !px-3 !text-xs"
                        aria-label={`Role for ${u.email}`}
                        value={u.role}
                        disabled={isMe}
                        title={isMe ? "You can't change your own role" : undefined}
                        onChange={(e) =>
                          void change(u, { role: e.target.value as Role }, `${u.email} is now ${e.target.value === 'ADMIN' ? 'an admin' : 'an employee'}.`)
                        }
                      >
                        <option value="EMPLOYEE">Employee</option>
                        <option value="ADMIN">Admin</option>
                      </select>
                    </td>
                    <td>
                      <span className={`text-xs font-medium ${u.is_active ? 'text-pine' : 'text-signal'}`}>
                        {u.is_active ? '✓ Active' : '– Deactivated'}
                      </span>
                    </td>
                    <td className="whitespace-nowrap text-graphite">{formatDate(u.last_login_at)}</td>
                    <td className="whitespace-nowrap text-graphite">{formatDate(u.created_at)}</td>
                    <td className="text-right whitespace-nowrap">
                      {isMe ? null : confirmId === u.id ? (
                        <span className="inline-flex gap-2">
                          <button type="button" className="btn-danger !py-1 !text-xs" onClick={() => void change(u, { is_active: false }, `${u.email} is deactivated and signed out.`)}>
                            Deactivate
                          </button>
                          <button type="button" className="btn-ghost !py-1 !text-xs" onClick={() => setConfirmId(null)}>
                            Cancel
                          </button>
                        </span>
                      ) : u.is_active ? (
                        <button type="button" className="btn-ghost !py-1 !text-xs" onClick={() => setConfirmId(u.id)}>
                          Deactivate
                        </button>
                      ) : (
                        <button type="button" className="btn-ghost !py-1 !text-xs" onClick={() => void change(u, { is_active: true }, `${u.email} can sign in again.`)}>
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
      {data && <Pagination page={page} pageSize={data.page_size} total={data.total} onPage={setPage} />}
    </>
  )
}
