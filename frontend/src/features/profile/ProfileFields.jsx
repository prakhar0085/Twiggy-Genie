import { Field, inputClass } from '../../components/ui.jsx'
import { ALLERGENS, CITIES, DIETS } from './profile.js'

export default function ProfileFields({ form, onChange }) {
  const set = (name) => (event) => onChange({ ...form, [name]: event.target.value })

  function toggle(allergen) {
    const chosen = form.allergens.includes(allergen)
      ? form.allergens.filter((a) => a !== allergen)
      : [...form.allergens, allergen]
    onChange({ ...form, allergens: chosen })
  }

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="City">
          <select className={inputClass} value={form.city} onChange={set('city')}>
            {CITIES.map((city) => (
              <option key={city}>{city}</option>
            ))}
          </select>
        </Field>
        <Field label="Diet">
          <select className={inputClass} value={form.diet} onChange={set('diet')}>
            {DIETS.map((diet) => (
              <option key={diet.value} value={diet.value}>
                {diet.label}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <fieldset>
        <legend className="text-sm font-medium">Allergies</legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {ALLERGENS.map((allergen) => (
            <label
              key={allergen.value}
              className="flex items-center gap-2 rounded-full border border-gray-300 px-3 py-1 text-sm has-checked:border-orange-500 has-checked:bg-orange-50"
            >
              <input
                type="checkbox"
                checked={form.allergens.includes(allergen.value)}
                onChange={() => toggle(allergen.value)}
              />
              {allergen.label}
            </label>
          ))}
        </div>
      </fieldset>
      <Field label="Other allergies" hint="Separate with commas. These are matched by dish name only.">
        <input className={inputClass} value={form.other} onChange={set('other')} placeholder="fish, sesame" />
      </Field>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Usual budget (₹)">
          <input
            className={inputClass}
            type="number"
            min="1"
            max="100000"
            required
            value={form.default_budget}
            onChange={set('default_budget')}
          />
        </Field>
        <Field label="Delivery address">
          <input className={inputClass} maxLength={200} value={form.address_line} onChange={set('address_line')} />
        </Field>
      </div>
    </>
  )
}
