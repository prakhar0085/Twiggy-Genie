import { Link } from 'react-router-dom'

import { useAuth } from '../../app/auth.jsx'
import { Card } from '../../components/ui.jsx'
import { DIETS } from '../profile/profile.js'

export default function HomePage() {
  const { user } = useAuth()
  const { diet, city, allergens, default_budget: budget } = user.profile
  const dietLabel = DIETS.find((d) => d.value === diet)?.label

  return (
    <Card title="Order by asking">
      <p className="text-gray-700">
        {dietLabel} · {city} · budget ₹{budget} · allergies:{' '}
        {allergens.length ? allergens.join(', ').replaceAll('_', ' ') : 'none'}
      </p>
      <p className="mt-3 text-gray-600">
        The chat is being built. You can <Link to="/profile" className="text-orange-700 underline">update your profile</Link> now.
      </p>
    </Card>
  )
}
