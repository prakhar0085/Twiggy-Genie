import { Link, NavLink } from 'react-router-dom'

import { useAuth } from '../app/auth.jsx'

const link = ({ isActive }) =>
  isActive ? 'font-semibold text-orange-700' : 'text-gray-700 hover:text-orange-700'

export default function Layout({ children }) {
  const { user, logout } = useAuth()

  async function signOut() {
    await logout()
    // A full reload drops everything the page remembered about this user.
    window.location.assign('/login')
  }

  return (
    <div className="min-h-screen bg-orange-50/40 text-gray-900">
      <header className="border-b border-orange-100 bg-white">
        <nav className="mx-auto flex max-w-5xl items-center gap-5 px-4 py-3">
          <Link to="/" className="mr-auto text-xl font-bold text-orange-700">
            Twiggy Genie
          </Link>
          {user ? (
            <>
              <NavLink to="/" end className={link}>Home</NavLink>
              <NavLink to="/profile" className={link}>Profile</NavLink>
              <button type="button" onClick={signOut} className="text-gray-700 hover:text-orange-700">
                Log out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className={link}>Log in</NavLink>
              <NavLink to="/signup" className={link}>Sign up</NavLink>
            </>
          )}
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">{children}</main>
    </div>
  )
}
