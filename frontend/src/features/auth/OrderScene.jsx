import curry from '../../assets/fluent/curry_rice.png'
import custard from '../../assets/fluent/custard.png'
import leaf from '../../assets/fluent/leafy_green.png'
import scooter from '../../assets/fluent/motor_scooter.png'
import pepper from '../../assets/fluent/hot_pepper.png'
import pot from '../../assets/fluent/pot_of_food.png'

// Decoration only: an example of an order, so the images are hidden from screen readers.
function Float({ src, className, delay = 0 }) {
  return (
    <img src={src} alt="" aria-hidden="true" style={{ animationDelay: `${delay}s` }}
      className={`float absolute drop-shadow-lg ${className}`} />
  )
}

export default function OrderScene() {
  return (
    <figure aria-label="Example: asking Genie for food and getting a preview" className="relative w-full py-8">
      <Float src={pot} className="top-0 left-0 w-9" delay={1.4} />
      <Float src={pepper} className="top-0 right-0 w-9" />
      <Float src={leaf} className="bottom-0 left-0 w-8" delay={0.8} />
      <Float src={custard} className="right-0 bottom-0 w-8" delay={0.4} />

      <div aria-hidden="true" className="relative mx-auto w-full max-w-[15rem] space-y-2">
        <p className="rise ml-auto w-fit rounded-xl rounded-br-sm bg-brand-600 px-3 py-1.5 text-xs text-white shadow-sm">
          Something spicy under ₹300
        </p>
        <div className="rise rounded-xl bg-white p-2.5 shadow-md">
          <div className="flex items-center gap-2">
            <img src={curry} alt="" className="w-10" />
            <div className="min-w-0 text-xs">
              <p className="font-semibold">Kadai Paneer</p>
              <p className="text-stone-500">Tadka Cafe 73 · 27 min</p>
            </div>
            <p className="ml-auto self-start text-xs font-semibold">₹272</p>
          </div>
          <p className="mt-2 rounded-lg bg-brand-600 py-1 text-center text-[11px] font-semibold text-white">
            Yes, place order
          </p>
        </div>
        <p className="rise flex w-fit items-center gap-1.5 rounded-lg bg-white py-1 pr-2.5 pl-2 text-[11px] font-medium shadow-sm">
          <img src={scooter} alt="" className="w-5" />
          Out for delivery
        </p>
      </div>
    </figure>
  )
}
