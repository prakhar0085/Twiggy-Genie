import { useState } from 'react'

export const inputClass =
  'mt-1.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-[15px] transition-colors placeholder:text-stone-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100'

export function Field({ label, hint, children }) {
  return (
    <label className="block text-sm font-medium text-stone-700">
      {label}
      {children}
      {hint && <span className="mt-1 block text-xs font-normal text-stone-500">{hint}</span>}
    </label>
  )
}

const VARIANTS = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700',
  secondary: 'border border-stone-300 bg-white text-stone-700 hover:border-stone-400 hover:bg-stone-50',
}

export function Button({ children, variant = 'primary', className = '', ...props }) {
  return (
    <button
      className={`rounded-lg px-4 py-2 text-sm font-semibold transition-colors active:translate-y-px disabled:opacity-40 ${VARIANTS[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}

export function Notice({ tone = 'error', children }) {
  if (!children) return null
  const styles =
    tone === 'error' ? 'border-red-200 bg-red-50 text-red-800' : 'border-green-200 bg-green-50 text-green-800'
  return (
    <p role={tone === 'error' ? 'alert' : 'status'} className={`rounded-lg border px-3 py-2 text-sm ${styles}`}>
      {children}
    </p>
  )
}

export function Card({ title, aside, children }) {
  return (
    <section className="rounded-xl border border-stone-200 bg-white p-5">
      {title && (
        <header className="mb-3 flex items-baseline justify-between gap-3">
          <h2 className="text-[15px] font-semibold">{title}</h2>
          {aside && <span className="text-xs text-stone-500">{aside}</span>}
        </header>
      )}
      {children}
    </section>
  )
}

export function PasswordInput(props) {
  const [shown, setShown] = useState(false)
  return (
    <span className="relative block">
      <input {...props} type={shown ? 'text' : 'password'} className={`${inputClass} pr-16`} />
      <button type="button" onClick={() => setShown(!shown)} aria-pressed={shown}
        className="absolute top-1/2 right-2 mt-[3px] -translate-y-1/2 rounded px-1.5 text-xs font-medium text-stone-500 hover:text-ink">
        {shown ? 'Hide' : 'Show'}
      </button>
    </span>
  )
}
