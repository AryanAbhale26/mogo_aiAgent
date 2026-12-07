import { Navigate, Route, Routes } from 'react-router'
import { RequireAuth } from './auth/RequireAuth'
import { AdminLayout } from './features/admin/AdminLayout'
import { AuditLogsPage } from './features/admin/AuditLogsPage'
import { DashboardPage } from './features/admin/DashboardPage'
import { DocumentDetailPage } from './features/admin/DocumentDetailPage'
import { DocumentsPage } from './features/admin/DocumentsPage'
import { IngestionPage } from './features/admin/IngestionPage'
import { SettingsPage } from './features/admin/SettingsPage'
import { UploadPage } from './features/admin/UploadPage'
import { UsersPage } from './features/admin/UsersPage'
import { WorkspacesPage } from './features/admin/WorkspacesPage'
import { LoginPage } from './features/auth/LoginPage'
import { ChatPage } from './features/chat/ChatPage'
import { LandingPage } from './features/landing/LandingPage'
import { CaseStudiesPage, ContactPage, ProductPage } from './features/landing/PublicPages'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/product" element={<ProductPage />} />
      <Route path="/case-studies" element={<CaseStudiesPage />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/login" element={<LoginPage />} />
      {/* Employees and admins both use the chat portal; the backend checks every request. */}
      <Route
        path="/portal"
        element={
          <RequireAuth>
            <ChatPage />
          </RequireAuth>
        }
      />
      {/* Admins only. The screens hide for others, and the backend refuses every admin API call from non-admins. */}
      <Route
        path="/admin"
        element={
          <RequireAuth role="ADMIN">
            <AdminLayout />
          </RequireAuth>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="documents/:documentId" element={<DocumentDetailPage />} />
        <Route path="upload" element={<UploadPage />} />
        <Route path="ingestion" element={<IngestionPage />} />
        <Route path="users" element={<UsersPage />} />
        <Route path="audit" element={<AuditLogsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        {/* Platform owner only; the page sends anyone else back, and the backend refuses them. */}
        <Route path="companies" element={<WorkspacesPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
