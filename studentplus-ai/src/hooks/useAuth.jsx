import { createContext, useContext, useState, useEffect } from 'react'
import { authService } from '../services/api'

const AuthContext = createContext(null)

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('sp_token')
    if (token) {
      authService.me()
        .then(r => setUser(r.data))
        .catch(() => localStorage.removeItem('sp_token'))
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  const login = async (credentials) => {
    const res = await authService.login(credentials)
    localStorage.setItem('sp_token', res.data.access_token)
    setUser(res.data.user)
    return res.data
  }

  const register = async (details) => {
    const res = await authService.register(details)
    localStorage.setItem('sp_token', res.data.access_token)
    setUser(res.data.user)
    return res.data
  }

  const logout = async () => {
    try {
      await authService.logout()
    } catch {
      // Sign out locally even if the server is temporarily unavailable.
    }
    localStorage.removeItem('sp_token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
