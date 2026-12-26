import curry from '../assets/fluent/curry_rice.png'
import custard from '../assets/fluent/custard.png'
import greens from '../assets/fluent/leafy_green.png'
import pot from '../assets/fluent/pot_of_food.png'
import pan from '../assets/fluent/shallow_pan_of_food.png'
import bread from '../assets/fluent/stuffed_flatbread.png'

// The menu data has no pictures, so a dish gets one for its kind, judged by name.
// The first match wins, so specific kinds come before general ones.
const KINDS = [
  [/jamun|rasmalai|custard|brownie|chikki|jalebi/i, custard],
  [/salad|sprouts|quinoa/i, greens],
  [/biryani|rice|khichdi|pulao/i, curry],
  [/dosa|uttapam|upma|idli/i, pan],
  [/paratha|roti|naan|pav|roll|vada|puri|bhature|dabeli/i, bread],
  [/paneer|curry|dal|masala|chicken|mutton|josh|crab|prawn|sambar|manchurian/i, pot],
]

export default function DishArt({ name, className = 'h-12 w-12' }) {
  const art = KINDS.find(([pattern]) => pattern.test(name))?.[1] ?? pan
  return (
    <span aria-hidden="true" className={`grid shrink-0 place-items-center rounded-lg bg-brand-50 ${className}`}>
      <img src={art} alt="" className="h-3/4 w-3/4" />
    </span>
  )
}
