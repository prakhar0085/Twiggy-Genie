import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

// Tailwind removes the browser's default text styling, so each element gets its own.
const styles = {
  p: (props) => <p className="my-2 first:mt-0 last:mb-0" {...props} />,
  ul: (props) => <ul className="my-2 list-disc space-y-1 pl-5 marker:text-brand-500" {...props} />,
  ol: (props) => <ol className="my-2 list-decimal space-y-1 pl-5 marker:text-stone-500" {...props} />,
  strong: (props) => <strong className="font-semibold text-ink" {...props} />,
  h1: (props) => <p className="my-2 font-semibold" {...props} />,
  h2: (props) => <p className="my-2 font-semibold" {...props} />,
  h3: (props) => <p className="my-2 font-semibold" {...props} />,
  table: (props) => (
    <div className="my-2 overflow-x-auto">
      <table className="w-full border-collapse text-sm" {...props} />
    </div>
  ),
  th: (props) => <th className="border-b border-stone-300 px-2 py-1 text-left font-semibold" {...props} />,
  td: (props) => <td className="border-b border-stone-100 px-2 py-1 align-top" {...props} />,
  code: (props) => <code className="rounded bg-stone-100 px-1 text-sm break-all" {...props} />,
}

export default function Reply({ text }) {
  return (
    <div className="mt-2 text-sm leading-relaxed text-stone-800">
      {/* Model text: no links or images, which could send data elsewhere. */}
      <Markdown remarkPlugins={[remarkGfm]} components={styles} disallowedElements={['a', 'img']}
        unwrapDisallowed>
        {text}
      </Markdown>
    </div>
  )
}
