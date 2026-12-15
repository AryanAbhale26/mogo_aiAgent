import { Navigate, Route, Routes } from 'react-router'
import { RequireAuth } from './auth/RequireAuth'
import { AdminLayout } from './features/admin/AdminLayout'
import { AuditLogsPage } from './features/admin/AuditLogsPage'
import { DashboardPage } from './features/admin/DashboardPage'
import { NotForDemo } from './features/admin/NotForDemo'
import { DocumentDetailPage } from './features/admin/DocumentDetailPage'
import { DocumentsPage } from './features/admin/DocumentsPage'
import { IngestionPage } from './features/admin/IngestionPage'
import { SettingsPage } from './features/admin/SettingsPage'
import { UploadPage } from './features/admin/UploadPage'
import { UsersPage } from './features/admin/UsersPage'
import { ForgotPasswordPage } from './features/auth/ForgotPasswordPage'
import { LoginPage } from './features/auth/LoginPage'
import { ResetPasswordPage } from './features/auth/ResetPasswordPage'
import { DemoResetPage } from './features/demo/DemoResetPage'
import { ChatPage } from './features/chat/ChatPage'
import { LandingPage } from './features/landing/LandingPage'
import { CompaniesPage } from './features/platform/CompaniesPage'
import { PlatformLayout } from './features/platform/PlatformLayout'
import { CaseStudiesPage, ContactPage, ProductPage } from './features/landing/PublicPages'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/product" element={<ProductPage />} />
      <Route path="/case-studies" element={<CaseStudiesPage />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/demo-reset" element={<DemoResetPage />} />
      {/* Company employees and admins use the chat; the super admin can too, inside a company they opened. */}
      <Route
        path="/portal"
        element={
          <RequireAuth role={['ADMIN', 'EMPLOYEE']}>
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
        <Route index element={<NotForDemo><DashboardPage /></NotForDemo>} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="documents/:documentId" element={<DocumentDetailPage />} />
        <Route path="upload" element={<UploadPage />} />
        <Route path="ingestion" element={<IngestionPage />} />
        <Route path="users" element={<NotForDemo><UsersPage /></NotForDemo>} />
        <Route path="audit" element={<NotForDemo><AuditLogsPage /></NotForDemo>} />
        <Route path="settings" element={<NotForDemo><SettingsPage /></NotForDemo>} />
      </Route>
      {/* Mogo's super admin only: companies and their admins. No company data lives here. */}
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
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
