import { createContext, useContext, useEffect, useState } from 'react'

import * as account from '../api/account.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [problem, setProblem] = useState('')

  useEffect(() => {
    account
      .getMe()
      .then(setUser)
      .catch((error) => {
        if (error.status !== 401) setProblem(error.message)
      })
      .finally(() => setLoading(false))
  }, [])

  const value = {
    user,
    loading,
    problem,
    setUser,
    signup: async (email, password, profile) =>
      setUser(await account.signup(email, password, profile)),
    login: async (email, password) => setUser(await account.login(email, password)),
    logout: async () => {
      await account.logout()
      setUser(null)
    },
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
