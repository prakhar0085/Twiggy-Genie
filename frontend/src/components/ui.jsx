export const inputClass =
  'mt-1 w-full rounded-lg border border-gray-300 bg-white px-3 py-2 focus:border-orange-500 focus:outline-none focus:ring-2 focus:ring-orange-200'

export function Field({ label, hint, children }) {
  return (
    <label className="block text-sm font-medium">
      {label}
      {children}
      {hint && <span className="mt-1 block font-normal text-gray-500">{hint}</span>}
    </label>
  )
}

export function Button({ children, variant = 'primary', ...props }) {
  const styles =
    variant === 'primary'
      ? 'bg-orange-600 text-white hover:bg-orange-700'
      : 'border border-gray-300 bg-white hover:bg-gray-50'
  return (
    <button className={`rounded-lg px-4 py-2 font-medium disabled:opacity-50 ${styles}`} {...props}>
      {children}
    </button>
  )
}

export function Notice({ tone = 'error', children }) {
  if (!children) return null
  const styles = tone === 'error' ? 'bg-red-50 text-red-800' : 'bg-green-50 text-green-800'
  return (
    <p role={tone === 'error' ? 'alert' : 'status'} className={`rounded-lg px-3 py-2 text-sm ${styles}`}>
      {children}
    </p>
  )
}

export function Card({ title, children }) {
  return (
    <section className="rounded-xl border border-orange-100 bg-white p-6 shadow-sm">
      {title && <h2 className="mb-4 text-lg font-semibold">{title}</h2>}
      {children}
    </section>
  )
}
