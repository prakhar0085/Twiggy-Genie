import DietMark from '../../components/DietMark.jsx'
import { Field, inputClass } from '../../components/ui.jsx'
import { ALLERGENS, CITIES, DIETS } from './profile.js'

export default function ProfileFields({ form, onChange, compact = false }) {
  const gap = compact ? 'px-2 py-1 text-xs' : 'px-3 py-2.5 text-sm'
  const set = (name) => (event) => onChange({ ...form, [name]: event.target.value })

  function toggle(allergen) {
    const chosen = form.allergens.includes(allergen)
      ? form.allergens.filter((a) => a !== allergen)
      : [...form.allergens, allergen]
    onChange({ ...form, allergens: chosen })
  }

  return (
    <>
      <Field label="City">
        <select className={inputClass} value={form.city} onChange={set('city')}>
          {CITIES.map((city) => (
            <option key={city}>{city}</option>
          ))}
        </select>
      </Field>

      <fieldset>
        <legend className="text-sm font-medium text-stone-700">Diet</legend>
        <div className="mt-1.5 grid grid-cols-2 gap-2">
          {DIETS.map((diet) => (
            <label key={diet.value}
              className={`${gap} flex cursor-pointer items-center gap-2 rounded-lg border border-stone-300 font-medium transition-colors hover:border-stone-400 has-checked:border-brand-600 has-checked:bg-brand-50 has-focus-visible:outline-2 has-focus-visible:outline-brand-500`}>
              <input type="radio" name="diet" className="sr-only" value={diet.value}
                checked={form.diet === diet.value} onChange={set('diet')} />
              <DietMark type={diet.value === 'jain' ? 'veg' : diet.value === 'eggetarian' ? 'egg' : diet.value} />
              {diet.label}
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend className="text-sm font-medium">Allergies</legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {ALLERGENS.map((allergen) => (
            <label
              key={allergen.value}
              className={`${compact ? 'gap-1.5 px-2 py-0.5 text-xs' : 'gap-2 px-3 py-1.5 text-sm'} flex items-center rounded-md border border-stone-300 transition-colors hover:border-stone-400 has-checked:border-brand-600 has-checked:bg-brand-50 has-checked:text-brand-700`}
            >
              <input
                type="checkbox"
                className="accent-brand-600"
                checked={form.allergens.includes(allergen.value)}
                onChange={() => toggle(allergen.value)}
              />
              {allergen.label}
            </label>
          ))}
        </div>
      </fieldset>
      <Field label="Other allergies" hint={compact ? undefined : 'Separate with commas. These are matched by dish name only.'}>
        <input className={inputClass} value={form.other} onChange={set('other')} placeholder="fish, sesame" />
      </Field>

      <div className={`grid sm:grid-cols-2 ${compact ? 'gap-2' : 'gap-4'}`}>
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
          <span className="mt-1.5 flex gap-1.5">
            {[300, 500, 800].map((amount) => (
              <button key={amount} type="button" aria-pressed={Number(form.default_budget) === amount}
                onClick={() => onChange({ ...form, default_budget: amount })}
                className="rounded-md border border-stone-300 px-2 py-0.5 text-xs font-medium text-stone-600 hover:border-brand-500 aria-pressed:border-brand-600 aria-pressed:bg-brand-50 aria-pressed:text-brand-700">
                ₹{amount}
              </button>
            ))}
          </span>
        </Field>
        <Field label="Delivery address">
          <input className={inputClass} maxLength={200} value={form.address_line} onChange={set('address_line')} />
        </Field>
      </div>
    </>
  )
}
