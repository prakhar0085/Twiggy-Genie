import OrderScene from './OrderScene.jsx'

// A split screen across the whole width: the example with its caption below it on one
// half, and a compact form in the middle of the other.
export default function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="rise grid min-h-[calc(100dvh-3.5rem-1px)] md:grid-cols-2">
      <aside className="hidden flex-col items-center justify-center gap-4 bg-gradient-to-br from-brand-100 to-brand-50 p-8 md:flex">
        <div className="w-full max-w-xs">
          <OrderScene />
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold tracking-tight">Dinner, described. Not scrolled for.</p>
          <p className="mt-1 text-sm text-stone-500">Nothing is ordered until you say yes.</p>
        </div>
      </aside>
      <section className="flex items-center justify-center bg-white p-6">
        <div className="w-full max-w-[20rem]">
          <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
          <p className="mt-0.5 mb-4 text-sm text-stone-500">{subtitle}</p>
          {children}
          <p className="mt-4 text-center text-sm text-stone-500">{footer}</p>
        </div>
      </section>
    </div>
  )
}
