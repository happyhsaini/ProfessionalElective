import { Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { AuthProvider, useAuth } from './hooks/useAuth'
import AppLayout from './components/layout/AppLayout'

// Pages
import Login from './pages/Login'
import Overview from './pages/Overview'
import AcademicRisk from './pages/AcademicRisk'
import Placement from './pages/Placement'
import Skills from './pages/Skills'
import ResumeAnalyzer from './pages/ResumeAnalyzer'
import Internship from './pages/Internship'
import Assistant from './pages/Assistant'
import Analytics from './pages/Analytics'

function ProtectedPage({ children }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center bg-slate-950 text-white">
        Loading...
      </div>
    )
  }

  if (!user) return <Navigate to="/login" replace />

  return children
}

export default function App() {
  return (
    <AuthProvider>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#1A1D2B',
            color: '#E8EAF0',
            border: '1px solid #2A2D3E',
            fontSize: '13px',
            borderRadius: '12px',
          }
        }}
      />

      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<ProtectedPage><AppLayout><Overview /></AppLayout></ProtectedPage>} />
        <Route path="/academic-risk" element={<ProtectedPage><AppLayout><AcademicRisk /></AppLayout></ProtectedPage>} />
        <Route path="/placement" element={<ProtectedPage><AppLayout><Placement /></AppLayout></ProtectedPage>} />
        <Route path="/skills" element={<ProtectedPage><AppLayout><Skills /></AppLayout></ProtectedPage>} />
        <Route path="/resume" element={<ProtectedPage><AppLayout><ResumeAnalyzer /></AppLayout></ProtectedPage>} />
        <Route path="/internship" element={<ProtectedPage><AppLayout><Internship /></AppLayout></ProtectedPage>} />
        <Route path="/assistant" element={<ProtectedPage><AppLayout><Assistant /></AppLayout></ProtectedPage>} />
        <Route path="/analytics" element={<ProtectedPage><AppLayout><Analytics /></AppLayout></ProtectedPage>} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </AuthProvider>
  )
}
