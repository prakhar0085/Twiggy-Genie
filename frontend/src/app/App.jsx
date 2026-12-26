import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'

import Layout from '../components/Layout.jsx'
import LoginPage from '../features/auth/LoginPage.jsx'
import SignupPage from '../features/auth/SignupPage.jsx'
import ChatPage from '../features/chat/ChatPage.jsx'
import ProfilePage from '../features/profile/ProfilePage.jsx'
import { AuthProvider, useAuth } from './auth.jsx'

function Private({ children }) {
  const { user, loading, problem } = useAuth()
  const location = useLocation()
  if (loading) return <p className="p-8 text-stone-500">Loading...</p>
  if (problem) return <p className="p-8 text-red-700">{problem}</p>
  return user ? children : <Navigate to="/login" replace state={{ from: location.pathname }} />
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Layout>
          <Routes>
            <Route path="/" element={<Private><ChatPage /></Private>} />
            <Route path="/profile" element={<Private><ProfilePage /></Private>} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Layout>
      </AuthProvider>
    </BrowserRouter>
  )
}
