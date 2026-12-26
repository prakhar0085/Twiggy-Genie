import { Link, NavLink, useLocation } from 'react-router-dom'

import { useAuth } from '../app/auth.jsx'

const link = ({ isActive }) =>
  `rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
    isActive ? 'bg-stone-100 text-ink' : 'text-stone-500 hover:text-ink'
  }`

export default function Layout({ children }) {
  const { user, logout } = useAuth()
  // Chat, login and signup use the whole width, so their header does too.
  const wide = ['/', '/login', '/signup'].includes(useLocation().pathname)

  async function signOut() {
    await logout()
    // A full reload drops everything the page remembered about this user.
    window.location.assign('/login')
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-stone-200 bg-white">
        <nav className={`flex h-14 items-center gap-1 ${wide ? 'px-6' : 'mx-auto max-w-6xl px-4'}`}>
          <Link to="/" className="mr-auto flex items-center gap-2">
            <span className="grid h-7 w-7 place-items-center rounded-lg bg-brand-600 text-sm font-bold text-white">
              T
            </span>
            <span className="text-[17px] font-semibold tracking-tight">
              Twiggy <span className="text-brand-600">Genie</span>
            </span>
          </Link>
          {user ? (
            <>
              <NavLink to="/" end className={link}>Chat</NavLink>
              <NavLink to="/profile" className={link}>Profile</NavLink>
              <button type="button" onClick={signOut}
                className="rounded-md px-3 py-1.5 text-sm font-medium text-stone-500 hover:text-ink">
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
      <main className={wide ? '' : 'mx-auto max-w-6xl px-4 py-5'}>{children}</main>
    </div>
  )
}
