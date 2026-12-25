export const CITIES = ['Bengaluru', 'Chennai', 'Delhi', 'Hyderabad', 'Mumbai', 'Pune']

export const DIETS = [
  { value: 'veg', label: 'Vegetarian' },
  { value: 'jain', label: 'Jain' },
  { value: 'eggetarian', label: 'Eggetarian' },
  { value: 'nonveg', label: 'Non-vegetarian' },
]

export const ALLERGENS = [
  { value: 'peanut', label: 'Peanut' },
  { value: 'tree_nut', label: 'Tree nuts' },
  { value: 'dairy', label: 'Dairy' },
  { value: 'gluten', label: 'Gluten' },
  { value: 'soy', label: 'Soy' },
  { value: 'egg', label: 'Egg' },
  { value: 'shellfish', label: 'Shellfish' },
]
const KNOWN = ALLERGENS.map((a) => a.value)

export const emptyProfile = {
  city: 'Bengaluru',
  diet: 'veg',
  allergens: [],
  other: '',
  default_budget: 500,
  address_line: '',
}

// The form keeps allergies it has no checkbox for in a free-text box.
export function toForm(profile) {
  return {
    ...profile,
    allergens: profile.allergens.filter((a) => KNOWN.includes(a)),
    other: profile.allergens.filter((a) => !KNOWN.includes(a)).join(', '),
  }
}

export function toProfile({ other, ...form }) {
  const typed = other.split(',').map((term) => term.trim()).filter(Boolean)
  return {
    ...form,
    allergens: [...form.allergens, ...typed],
    default_budget: Number(form.default_budget),
  }
}
