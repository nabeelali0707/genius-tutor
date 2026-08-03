import { Info } from 'lucide-react'

/**
 * Shell used by every result: surface card, 1px border, 8px radius, 24px body
 * padding, with a thin header strip for the title and any actions (copy, zoom,
 * download). Slides in with a 200ms fade + 4px rise.
 */
/** `bodyClassName` replaces the default 24px padding (the mind map needs none). */
export default function OutputCard({ title, actions, children, fallbackUsed = false, bodyClassName }) {
  return (
    <article className="card animate-fade-in overflow-hidden">
      <div className="flex items-center justify-between gap-3 border-b border-line px-6 py-3">
        <h2 className="text-h2 text-primary">{title}</h2>
        {actions ? <div className="flex shrink-0 items-center gap-1.5">{actions}</div> : null}
      </div>

      <div className={bodyClassName ?? 'p-6'}>{children}</div>

      {fallbackUsed && (
        <p className="flex items-center gap-2 border-t border-line px-6 py-3 text-caption text-secondary">
          <Info size={14} strokeWidth={1.75} aria-hidden="true" />
          Served from the cached example — the model was unavailable.
        </p>
      )}
    </article>
  )
}

/**
 * ELI5 body: the plain explanation, then the analogy set apart by a subtle
 * left border rather than a heading block.
 */
export function Eli5Content({ data }) {
  return (
    <div className="space-y-5">
      <p className="text-body text-primary">{data.explanation}</p>

      {data.analogy && (
        <div className="border-l border-line pl-4">
          <p className="mb-1 text-caption uppercase tracking-wide text-secondary">Analogy</p>
          <p className="text-body text-secondary">{data.analogy}</p>
        </div>
      )}
    </div>
  )
}
