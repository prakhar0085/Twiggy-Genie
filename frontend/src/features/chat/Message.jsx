import DishCards from './DishCards.jsx'
import PreviewCard from './PreviewCard.jsx'
import Progress from './Progress.jsx'
import Reply from './Reply.jsx'
import ToolTrace from './ToolTrace.jsx'
import useTypewriter from './useTypewriter.js'

const PREVIEW_STARTS = 'Order preview from'

export default function Message({ message, latest, shop, onConfirm, onChange }) {
  // With a card to show, keep only what was said before the written preview.
  const full = message.preview ? message.text.split(PREVIEW_STARTS)[0].trim() : message.text
  const text = useTypewriter(full, message.live)
  const typing = text.length < full.length

  // Once a preview exists the choosing is over, so the cards give way to it.
  const dishes = message.preview ? null : message.tools.findLast((t) => t.dishes)?.dishes

  if (message.role === 'notice') {
    return (
      <p data-notice className="rise flex items-center gap-3 text-xs text-stone-500">
        <span className="h-px flex-1 bg-stone-200" />
        {message.text}
        <span className="h-px flex-1 bg-stone-200" />
      </p>
    )
  }
  if (message.role === 'user') {
    return (
      <div className="rise flex justify-end">
        <p className="max-w-[80%] rounded-2xl rounded-br-sm bg-brand-600 px-3.5 py-2 text-sm whitespace-pre-wrap text-white">
          {message.text}
        </p>
      </div>
    )
  }
  return (
    <div data-reply className="rise flex gap-3">
      <span aria-hidden="true" className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-md bg-brand-600 text-xs font-bold text-white">
        G
      </span>
      <div className="min-w-0 max-w-[36rem] flex-1">
      <ToolTrace tools={message.tools} latest={latest} />
      {message.preview && <PreviewCard preview={message.preview} onConfirm={onConfirm} onChange={onChange} />}
      {text && <Reply text={typing || message.pending ? `${text} ▍` : text} />}
      {dishes && !message.pending && <DishCards dishes={dishes} {...shop} />}
      {message.pending && !full && <Progress key={message.tools.length} tools={message.tools} />}
      {message.error && (
        <p role="alert" className="mt-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {message.error}
        </p>
      )}
      </div>
    </div>
  )
}
