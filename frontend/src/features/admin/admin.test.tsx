import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../auth/AuthContext'
import { RequireAuth } from '../../auth/RequireAuth'
import * as adminApi from '../../services/adminApi'
import * as api from '../../services/api'
import * as platformApi from '../../services/platformApi'
import type { Dashboard, DocumentDetail } from '../../types/admin'
import type { Role, TokenResponse } from '../../types/auth'
import { AdminLayout } from './AdminLayout'
import { DashboardPage } from './DashboardPage'
import { DocumentDetailPage } from './DocumentDetailPage'
import { UploadPage } from './UploadPage'
import { UsersPage } from './UsersPage'
import { CompaniesPage } from '../platform/CompaniesPage'
import { PlatformLayout } from '../platform/PlatformLayout'

vi.mock('../../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../../services/api')>()
  return { ...real, refreshSession: vi.fn(), logout: vi.fn() }
})
vi.mock('../../services/adminApi')
vi.mock('../../services/platformApi')

function session(role: Role): TokenResponse {
  return {
    access_token: 't',
    token_type: 'bearer',
    expires_in: 900,
    user: {
      id: 'me',
      name: role === 'ADMIN' ? 'Ada Admin' : 'Eli Employee',
      email: role === 'ADMIN' ? 'ada@example.com' : 'eli@example.com',
      role,
      is_active: true,
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
      last_login_at: null,
      workspace_id: role === 'SUPERADMIN' ? null : 'w1',
      workspace_name: role === 'SUPERADMIN' ? null : 'Acme',
    },
  }
}

function renderAdmin(path: string, role: Role = 'ADMIN') {
  vi.mocked(api.refreshSession).mockResolvedValue(session(role))
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route path="/portal" element={<p>Chat portal</p>} />
          <Route
            path="/admin"
            element={
              <RequireAuth role="ADMIN">
                <AdminLayout />
              </RequireAuth>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="upload" element={<UploadPage />} />
            <Route path="users" element={<UsersPage />} />
            <Route path="documents/:documentId" element={<DocumentDetailPage />} />
          </Route>
          <Route
            path="/platform"
            element={
              <RequireAuth role="SUPERADMIN">
                <PlatformLayout />
              </RequireAuth>
            }
          >
            <Route index element={<CompaniesPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

const dashboard: Dashboard = {
  documents: { total: 3, indexed: 2, processing: 0, failed: 1 },
  ingestion: { succeeded: 2, failed: 1 },
  total_users: 5,
  total_employees: 4,
  total_admins: 1,
  active_users: 5,
  recent_documents: [{ id: 'd1', original_filename: 'it-handbook.pdf', status: 'INDEXED', created_at: '2026-12-01T10:00:00Z' }],
  recent_activity: [],
}

beforeEach(() => {
  sessionStorage.clear()
  vi.mocked(adminApi.getDashboard).mockResolvedValue(dashboard)
})

describe('admin panel', () => {
  it('keeps employees out', async () => {
    renderAdmin('/admin', 'EMPLOYEE')
    expect(await screen.findByText('Chat portal')).toBeInTheDocument()
    expect(adminApi.getDashboard).not.toHaveBeenCalled()
  })

  it('shows live dashboard numbers', async () => {
    renderAdmin('/admin')
    const tiles = await screen.findByRole('region', { name: 'Documents' })
    expect(within(tiles).getByText('Total documents').nextSibling).toHaveTextContent('3')
    expect(within(tiles).getByText('Failed').nextSibling).toHaveTextContent('1')
    expect(screen.getByRole('link', { name: 'it-handbook.pdf' })).toHaveAttribute('href', '/admin/documents/d1')
    expect(screen.getByText('Indexed', { selector: 'span' })).toBeInTheDocument()
  })

  it('checks files before upload and shows what the server said', async () => {
    const user = userEvent.setup({ applyAccept: false })
    vi.mocked(adminApi.uploadDocuments).mockResolvedValue([
      { filename: 'guide.pdf', document: { id: 'd2' } as never, error: null },
      { filename: 'copy.txt', document: null, error: "copy.txt: the same file is already uploaded as 'a.txt'." },
    ])
    renderAdmin('/admin/upload')

    const input = await screen.findByLabelText('Choose files to upload')
    await user.upload(input, [
      new File(['%PDF'], 'guide.pdf', { type: 'application/pdf' }),
      new File(['x'], 'copy.txt', { type: 'text/plain' }),
      new File(['MZ'], 'virus.exe'),
    ])
    expect(screen.getByRole('alert')).toHaveTextContent('virus.exe: only PDF, DOCX and TXT')
    await user.click(screen.getByRole('button', { name: 'Upload 2 files' }))

    // Each file goes up with a name (by default the file name without its extension)
    expect(adminApi.uploadDocuments).toHaveBeenCalledWith([expect.any(File), expect.any(File)], ['guide', 'copy'])
    expect(await screen.findByText(/1 file is uploaded and being processed/)).toBeInTheDocument()
    expect(screen.getByText(/already uploaded as 'a.txt'/)).toBeInTheDocument()
  })

  it('creates accounts and protects your own role', async () => {
    const user = userEvent.setup()
    const me = session('ADMIN').user
    const page = { items: [me], total: 1, page: 1, page_size: 20 }
    vi.mocked(adminApi.listUsers).mockResolvedValue(page)
    vi.mocked(adminApi.createUser).mockResolvedValue({ ...me, id: 'u2', email: 'new@example.com', role: 'EMPLOYEE' })
    renderAdmin('/admin/users')

    expect(await screen.findByLabelText('Role for ada@example.com')).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    await user.type(screen.getByLabelText('Full name'), 'New Person')
    await user.type(screen.getByLabelText('Work email'), 'new@example.com')
    await user.type(screen.getByLabelText(/Temporary password/), 'long-enough-pw')
    await user.click(screen.getAllByRole('button', { name: 'Create account' }).at(-1)!)

    expect(adminApi.createUser).toHaveBeenCalledWith({
      name: 'New Person',
      email: 'new@example.com',
      password: 'long-enough-pw',
      role: 'EMPLOYEE',
    })
    expect(await screen.findByText('Created new@example.com as an employee.')).toBeInTheDocument()
  })

  it('shows a failed document with its error and lets you retry', async () => {
    const user = userEvent.setup()
    const failed = {
      id: 'd9',
      title: 'Data protection policy',
      original_filename: 'policy.pdf',
      mime_type: 'application/pdf',
      file_size: 2048,
      checksum: 'abc',
      status: 'FAILED',
      current_version: 1,
      indexed_version: null,
      chunk_count: null,
      page_count: null,
      last_error: 'Gemini is rate-limited right now. Wait a minute, then retry.',
      uploaded_by: { id: 'me', name: 'Ada Admin', email: 'ada@example.com' },
      created_at: '2026-12-01T10:00:00Z',
      updated_at: '2026-12-01T10:00:00Z',
      versions: [],
      jobs: [],
    } satisfies DocumentDetail
    vi.mocked(adminApi.getDocument).mockResolvedValue(failed)
    vi.mocked(adminApi.retryDocument).mockResolvedValue({ ...failed, status: 'RETRYING' })
    renderAdmin('/admin/documents/d9')

    expect(await screen.findByRole('heading', { name: 'Data protection policy' })).toBeInTheDocument()
    expect(screen.getByText('File: policy.pdf')).toBeInTheDocument()
    expect(screen.getAllByText(/rate-limited/).length).toBeGreaterThan(0)
    await user.click(screen.getByRole('button', { name: 'Retry ingestion' }))
    expect(adminApi.retryDocument).toHaveBeenCalledWith('d9')
    expect(await screen.findByText('Retry started.')).toBeInTheDocument()
  })

  it('keeps company admins out of the super admin console', async () => {
    renderAdmin('/platform')
    expect(await screen.findByRole('region', { name: 'Documents' })).toBeInTheDocument() // sent to their own panel
    expect(screen.getByText('Acme').parentElement).toHaveTextContent('Workspace · Acme')
    expect(screen.queryByRole('link', { name: 'Companies' })).not.toBeInTheDocument()
    expect(platformApi.listWorkspaces).not.toHaveBeenCalled()
  })

  it('lets the super admin open a company and work inside it', async () => {
    const user = userEvent.setup()
    const acme = { id: 'w1', name: 'Acme', slug: 'acme', is_active: true, created_at: '2026-12-01T10:00:00Z', updated_at: '2026-12-01T10:00:00Z', user_count: 2, admin_count: 1, document_count: 3 }
    vi.mocked(platformApi.listWorkspaces).mockResolvedValue([acme])
    renderAdmin('/platform', 'SUPERADMIN')

    await user.click(await screen.findByRole('button', { name: 'Open Acme' }))
    expect(await screen.findByRole('region', { name: 'Documents' })).toBeInTheDocument() // Acme's dashboard
    expect(screen.getByText('Acme').parentElement).toHaveTextContent('Workspace · Acme')
    expect(JSON.parse(sessionStorage.getItem('mogo.company')!)).toEqual({ id: 'w1', name: 'Acme' })

    await user.click(screen.getByRole('button', { name: /All companies/ }))
    expect(await screen.findByRole('heading', { name: 'Companies' })).toBeInTheDocument()
    expect(sessionStorage.getItem('mogo.company')).toBeNull()
  })

  it('keeps the super admin out of company panels until they open a company', async () => {
    vi.mocked(platformApi.listWorkspaces).mockResolvedValue([])
    renderAdmin('/admin', 'SUPERADMIN')
    expect(await screen.findByRole('heading', { name: 'Companies' })).toBeInTheDocument()
    expect(screen.getByText('Super admin')).toBeInTheDocument()
    expect(adminApi.getDashboard).not.toHaveBeenCalled()
  })

  it('lets the super admin add companies, suspend them and add admins', async () => {
    const user = userEvent.setup()
    const base = { slug: '', created_at: '2026-12-01T10:00:00Z', updated_at: '2026-12-01T10:00:00Z', user_count: 1, admin_count: 1, document_count: 0 }
    const acme = { ...base, id: 'w1', name: 'Acme', slug: 'acme', is_active: true }
    const globex = { ...base, id: 'w2', name: 'Globex', slug: 'globex', is_active: true }
    vi.mocked(platformApi.listWorkspaces).mockResolvedValue([acme, globex])
    vi.mocked(platformApi.createWorkspace).mockResolvedValue({ ...base, id: 'w3', name: 'Initech', slug: 'initech', is_active: true })
    vi.mocked(platformApi.updateWorkspace).mockResolvedValue({ ...globex, is_active: false })
    vi.mocked(platformApi.listAdmins).mockResolvedValue([session('ADMIN').user])
    vi.mocked(platformApi.addAdmin).mockResolvedValue({ ...session('ADMIN').user, id: 'a2', email: 'second@acme.com' })
    renderAdmin('/platform', 'SUPERADMIN')

    const rows = await screen.findAllByRole('row')
    await user.click(within(rows[2]).getByRole('button', { name: 'Suspend' }))
    await user.click(within(rows[2]).getByRole('button', { name: 'Suspend' })) // confirm
    expect(platformApi.updateWorkspace).toHaveBeenCalledWith('w2', { is_active: false })
    expect(await screen.findByText(/Globex is suspended/)).toBeInTheDocument()

    await user.click(within(rows[1]).getByRole('button', { name: 'Admins' }))
    expect(await screen.findByText('· ada@example.com')).toBeInTheDocument()
    const form = screen.getByRole('form', { name: 'Add an admin to Acme' })
    await user.type(within(form).getByLabelText('Admin name'), 'Second')
    await user.type(within(form).getByLabelText('Admin email'), 'second@acme.com')
    await user.type(within(form).getByLabelText('Admin temporary password'), 'long-enough-pw')
    await user.click(within(form).getByRole('button', { name: 'Add admin' }))
    expect(platformApi.addAdmin).toHaveBeenCalledWith('w1', { name: 'Second', email: 'second@acme.com', password: 'long-enough-pw' })
    expect(await screen.findByText('second@acme.com is now an admin of Acme.')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Add company' }))
    await user.type(screen.getByLabelText('Company name'), 'Initech')
    await user.type(screen.getByLabelText('First admin’s name'), 'Ian')
    await user.type(screen.getByLabelText('First admin’s email'), 'ian@initech.com')
    await user.type(screen.getByLabelText(/^Temporary password/), 'long-enough-pw')
    await user.click(screen.getByRole('button', { name: 'Create company' }))
    expect(platformApi.createWorkspace).toHaveBeenCalledWith({
      name: 'Initech',
      admin_name: 'Ian',
      admin_email: 'ian@initech.com',
      admin_password: 'long-enough-pw',
    })
    expect(await screen.findByText('Created Initech. ian@initech.com can now sign in as its admin.')).toBeInTheDocument()
  })
})
