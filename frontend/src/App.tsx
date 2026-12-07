import { Navigate, Route, Routes } from 'react-router'
import { RequireAuth } from './auth/RequireAuth'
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
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
