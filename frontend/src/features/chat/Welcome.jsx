import Icon from '../../components/Icon.jsx'

const IDEAS = [
  { title: 'Spicy and quick', text: 'Something spicy under ₹300 that arrives in 30 minutes' },
  { title: 'Light lunch', text: 'A light lunch under ₹250' },
  { title: 'Sweet tooth', text: 'A dessert under ₹150' },
  { title: 'For the table', text: 'Biryani for two' },
]

const GREETINGS = {
  breakfast: 'Good morning',
  lunch: 'Lunch time',
  snack: 'Snack time',
  dinner: 'Good evening',
  'late night': 'Up late?',
}

export default function Welcome({ meal, ideas, onPick }) {
  // Real dishes for this time of day when we have them, general examples otherwise.
  const cards = ideas.length
    ? ideas.map((idea) => ({
        title: idea.dish,
        note: `From ₹${idea.from_price} near you`,
        text: `Get me ${idea.dish.toLowerCase()}`,
      }))
    : IDEAS.map((idea) => ({ ...idea, note: idea.text }))
  return (
    <div className="rise mx-auto flex min-h-full max-w-xl flex-col justify-center py-6">
      <p className="text-sm text-stone-500">{GREETINGS[meal] ?? 'Hello'}</p>
      <h1 className="text-2xl font-semibold tracking-tight">What are you eating?</h1>
      <p className="mt-2 text-stone-600">
        Say it in your own words. Your diet and allergies are applied to every search, and
        nothing is ordered until you say yes.
      </p>
      <div className="mt-6 grid gap-2 sm:grid-cols-2">
        {cards.map((idea) => (
          <button key={idea.title} type="button" onClick={() => onPick(idea.text)}
            className="group relative rounded-xl border border-stone-200 bg-white p-4 pr-9 text-left transition hover:-translate-y-0.5 hover:border-brand-500 hover:shadow-sm">
            <Icon name="send" className="absolute top-4 right-3 h-4 w-4 text-stone-300 transition group-hover:translate-x-0.5 group-hover:text-brand-600" />
            <span className="block text-sm font-semibold">{idea.title}</span>
            <span className="mt-0.5 block text-sm text-stone-500">{idea.note}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
