const MARKS = {
  veg: { color: 'border-green-700 text-green-700', label: 'Vegetarian' },
  egg: { color: 'border-amber-600 text-amber-600', label: 'Contains egg' },
  nonveg: { color: 'border-red-800 text-red-800', label: 'Non-vegetarian' },
}

// The square mark Indian menus use.
export default function DietMark({ type }) {
  const mark = MARKS[type]
  if (!mark) return null
  return (
    <span title={mark.label} role="img" aria-label={mark.label}
      className={`grid h-3.5 w-3.5 shrink-0 place-items-center rounded-[3px] border-[1.5px] ${mark.color}`}>
      <span className="h-1.5 w-1.5 rounded-sm bg-current" />
    </span>
  )
}
