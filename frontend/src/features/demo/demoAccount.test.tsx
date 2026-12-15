import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../auth/AuthContext'
import { RequireAuth } from '../../auth/RequireAuth'
import * as adminApi from '../../services/adminApi'
import * as api from '../../services/api'
import type { DocumentItem } from '../../types/admin'
import type { TokenResponse } from '../../types/auth'
import { AdminLayout } from '../admin/AdminLayout'
import { DashboardPage } from '../admin/DashboardPage'
import { DocumentsPage } from '../admin/DocumentsPage'
import { NotForDemo } from '../admin/NotForDemo'
import { UploadPage } from '../admin/UploadPage'
import { UsersPage } from '../admin/UsersPage'
import { DemoResetPage } from './DemoResetPage'

vi.mock('../../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../../services/api')>()
  return { ...real, refreshSession: vi.fn(), logout: vi.fn(), demoResetPreview: vi.fn(), demoReset: vi.fn() }
})
vi.mock('../../services/adminApi')

function session(isDemo: boolean): TokenResponse {
  return {
    access_token: 't',
    token_type: 'bearer',
    expires_in: 900,
    user: {
      id: 'me',
      name: isDemo ? 'Demo Visitor' : 'Ada Admin',
      email: isDemo ? 'demo@example.com' : 'ada@example.com',
      role: 'ADMIN',
      is_active: true,
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
      last_login_at: null,
      workspace_id: 'w1',
      workspace_name: 'Demo Co',
      is_demo: isDemo,
      question_limit: isDemo ? 4 : null,
      questions_left: isDemo ? 4 : null,
    },
  }
}

function doc(id: string, name: string, uploaderId: string): DocumentItem {
  return {
    id,
    title: name,
    original_filename: name,
    mime_type: 'text/plain',
    file_size: 1200,
    checksum: 'x',
    status: 'INDEXED',
    current_version: 1,
    indexed_version: 1,
    chunk_count: 3,
    page_count: 1,
    last_error: null,
    uploaded_by: { id: uploaderId, name: uploaderId === 'me' ? 'Me' : 'Owner', email: null },
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
  } as DocumentItem
}

function renderAdmin(path: string, isDemo: boolean) {
  vi.mocked(api.refreshSession).mockResolvedValue(session(isDemo))
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/admin"
            element={
              <RequireAuth role="ADMIN">
                <AdminLayout />
              </RequireAuth>
            }
          >
            <Route index element={<NotForDemo><DashboardPage /></NotForDemo>} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="upload" element={<UploadPage />} />
            <Route path="users" element={<NotForDemo><UsersPage /></NotForDemo>} />
          </Route>
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.mocked(adminApi.listDocuments).mockResolvedValue({
    items: [doc('d1', 'sample-policy.pdf', 'owner'), doc('d2', 'my-notes.txt', 'me')],
    total: 2,
    page: 1,
    page_size: 20,
  })
  vi.mocked(adminApi.deleteDocument).mockReset()
})

describe('demo account in the admin area', () => {
  it('only shows Documents, Upload and Ingestion in the menu', async () => {
    renderAdmin('/admin/upload', true)
    const nav = await screen.findByRole('navigation', { name: 'Admin' })
    expect(within(nav).getByRole('link', { name: 'Upload documents' })).toBeInTheDocument()
    expect(within(nav).getByRole('link', { name: 'Documents' })).toBeInTheDocument()
    for (const hidden of ['Dashboard', 'Users', 'Audit logs', 'Settings']) {
      expect(within(nav).queryByRole('link', { name: hidden })).not.toBeInTheDocument()
    }
    expect(within(nav).getByText('Demo')).toBeInTheDocument()
  })

  it('is sent to Upload instead of the dashboard or users page', async () => {
    renderAdmin('/admin/users', true)
    expect(await screen.findByRole('heading', { name: 'Upload documents' })).toBeInTheDocument()
    expect(screen.getByText(/upload up to 2/)).toBeInTheDocument()
  })

  it('can delete only its own uploads', async () => {
    renderAdmin('/admin/documents', true)
    await screen.findAllByText('my-notes.txt') // the name, and the file name under it
    expect(screen.getByRole('button', { name: 'Delete my-notes.txt' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Delete sample-policy.pdf' })).not.toBeInTheDocument()
  })
})

describe('documents list delete', () => {
  it('lets a real admin delete any document after confirming', async () => {
    vi.mocked(adminApi.deleteDocument).mockResolvedValue()
    renderAdmin('/admin/documents', false)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete sample-policy.pdf' }))
    expect(adminApi.deleteDocument).not.toHaveBeenCalled()
    await userEvent.click(screen.getByRole('button', { name: 'Confirm delete' }))
    expect(adminApi.deleteDocument).toHaveBeenCalledWith('d1')
  })

  it('shows the server error when a delete fails', async () => {
    vi.mocked(adminApi.deleteDocument).mockRejectedValue(new api.ApiError('Still processing.', 409))
    renderAdmin('/admin/documents', false)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete my-notes.txt' }))
    await userEvent.click(screen.getByRole('button', { name: 'Confirm delete' }))
    expect(await screen.findByText('Still processing.')).toBeInTheDocument()
  })
})

function renderReset(path: string) {
  vi.mocked(api.refreshSession).mockResolvedValue(null)
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route path="/demo-reset" element={<DemoResetPage />} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('reset demo page', () => {
  beforeEach(() => {
    vi.mocked(api.demoResetPreview).mockReset()
    vi.mocked(api.demoReset).mockReset()
  })

  it('shows what will be wiped, and only resets when the button is pressed', async () => {
    vi.mocked(api.demoResetPreview).mockResolvedValue({
      email: 'demo@example.com',
      question_limit: 4,
      questions_left: 0,
      documents: 2,
      conversations: 3,
    })
    vi.mocked(api.demoReset).mockResolvedValue({
      documents_deleted: 2,
      documents_kept: 0,
      conversations_deleted: 3,
      questions_left: 4,
    })
    renderReset('/demo-reset?token=tok-123456789')
    expect(await screen.findByText(/delete the 2 document/)).toBeInTheDocument()
    expect(api.demoReset).not.toHaveBeenCalled()
    await userEvent.click(screen.getByRole('button', { name: 'Reset demo' }))
    expect(api.demoReset).toHaveBeenCalledWith('tok-123456789')
    expect(await screen.findByText('The demo is ready again.')).toBeInTheDocument()
    expect(screen.getByText('4 questions available')).toBeInTheDocument()
  })

  it('explains a used or expired link', async () => {
    vi.mocked(api.demoResetPreview).mockRejectedValue(
      new api.ApiError('This reset link is invalid, already used or expired.', 400),
    )
    renderReset('/demo-reset?token=old-token-123')
    expect(await screen.findByRole('alert')).toHaveTextContent('already used or expired')
    expect(screen.queryByRole('button', { name: 'Reset demo' })).not.toBeInTheDocument()
  })

  it('needs the link from the email', async () => {
    renderReset('/demo-reset')
    expect(await screen.findByRole('alert')).toHaveTextContent('needs the link')
  })
})

describe('document names', () => {
  it('asks for a name for every file and sends them with the upload', async () => {
    vi.mocked(adminApi.uploadDocuments).mockResolvedValue([])
    renderAdmin('/admin/upload', false)
    await screen.findByRole('heading', { name: 'Upload documents' })
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement
    await userEvent.upload(fileInput, new File(['hello'], 'it-handbook.pdf', { type: 'application/pdf' }))
    const name = await screen.findByLabelText('Document name for it-handbook.pdf')
    expect(name).toHaveValue('it-handbook')
    await userEvent.clear(name)
    expect(screen.getByText('Every document needs a name.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Upload 1 file' })).toBeDisabled()
    await userEvent.type(name, 'IT handbook 2026')
    await userEvent.click(screen.getByRole('button', { name: 'Upload 1 file' }))
    expect(adminApi.uploadDocuments).toHaveBeenCalledWith([expect.any(File)], ['IT handbook 2026'])
  })
})
