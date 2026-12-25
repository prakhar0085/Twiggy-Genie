import Markdown from 'react-markdown'

import PreviewCard from './PreviewCard.jsx'
import ToolTrace from './ToolTrace.jsx'

const PREVIEW_STARTS = 'Order preview from'

export default function Message({ message }) {
  if (message.role === 'notice') {
    return <p className="text-center text-sm text-gray-500">{message.text}</p>
  }
  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <p className="max-w-[85%] whitespace-pre-wrap rounded-2xl bg-orange-600 px-4 py-2 text-white">
          {message.text}
        </p>
      </div>
    )
  }
  // With a card to show, keep only what was said before the written preview.
  const text = message.preview ? message.text.split(PREVIEW_STARTS)[0].trim() : message.text
  return (
    <div className="max-w-[92%]">
      <ToolTrace tools={message.tools} />
      {message.preview && <PreviewCard preview={message.preview} />}
      {text && (
        <div className="mt-2 rounded-2xl border border-gray-200 bg-white px-4 py-2 leading-relaxed whitespace-pre-wrap">
          {/* Model text: no links or images, which could send data elsewhere. */}
          <Markdown disallowedElements={['a', 'img']} unwrapDisallowed>
            {text}
          </Markdown>
        </div>
      )}
      {message.pending && !text && <p className="mt-1 text-sm text-gray-500">Genie is working...</p>}
      {message.error && (
        <p role="alert" className="mt-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
          {message.error}
        </p>
      )}
    </div>
  )
}
