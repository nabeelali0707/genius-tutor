import { MODE_TITLES } from '../constants'

/**
 * Loading placeholder shaped like the output that is coming: paragraph lines
 * for ELI5, a node diagram for the mind map, alternating bubbles for the
 * dialogue, two lyric columns for the rap battle.
 */
export default function SkeletonLoader({ mode }) {
  return (
    <article className="card animate-fade-in overflow-hidden" aria-busy="true" aria-live="polite">
      <div className="flex items-center justify-between border-b border-line px-6 py-3">
        <span className="text-h2 text-secondary">{MODE_TITLES[mode] ?? 'Working'}</span>
        <span className="skeleton h-8 w-8 rounded-control" />
      </div>
      <div className="p-6">{BODIES[mode] ?? <TextSkeleton />}</div>
      <span className="sr-only">Generating…</span>
    </article>
  )
}

/** ELI5 — three paragraph lines plus the offset analogy block. */
function TextSkeleton() {
  return (
    <div className="space-y-5">
      <div className="space-y-2.5">
        <Bar className="w-full" />
        <Bar className="w-[92%]" />
        <Bar className="w-[78%]" />
      </div>
      <div className="space-y-2.5 border-l border-line pl-4">
        <Bar className="h-3 w-20" />
        <Bar className="w-[60%]" />
      </div>
    </div>
  )
}

/** Mind map — a root node with two branch rows. */
function DiagramSkeleton() {
  return (
    <div className="flex flex-col items-center gap-6 py-6">
      <span className="skeleton h-10 w-40 rounded-card" />
      <div className="flex w-full flex-wrap justify-center gap-4">
        <span className="skeleton h-8 w-28 rounded-card" />
        <span className="skeleton h-8 w-32 rounded-card" />
        <span className="skeleton h-8 w-24 rounded-card" />
      </div>
      <div className="flex w-full flex-wrap justify-center gap-3">
        <span className="skeleton h-6 w-20 rounded-card" />
        <span className="skeleton h-6 w-24 rounded-card" />
        <span className="skeleton h-6 w-16 rounded-card" />
        <span className="skeleton h-6 w-24 rounded-card" />
      </div>
    </div>
  )
}

/** Socratic — alternating left/right bubbles. */
function ChatSkeleton() {
  const widths = ['w-[70%]', 'w-[45%]', 'w-[80%]', 'w-[55%]']
  return (
    <div className="space-y-4">
      {widths.map((width, index) => {
        const isStudent = index % 2 === 1
        return (
          <div
            key={index}
            className={`flex items-start gap-2.5 ${isStudent ? 'flex-row-reverse' : ''}`}
          >
            <span className="skeleton mt-1 h-[18px] w-[18px] shrink-0 rounded-full" />
            <span className={`skeleton h-12 rounded-card ${width}`} />
          </div>
        )
      })}
    </div>
  )
}

/** Rap battle — two stacked lyric columns. */
function LyricSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 sm:gap-0">
      {[0, 1].map((column) => (
        <div
          key={column}
          className={column === 1 ? 'sm:border-l sm:border-line sm:pl-6' : 'sm:pr-6'}
        >
          <Bar className="mb-3 h-3 w-24" />
          <div className="space-y-2.5">
            <Bar className="w-full" />
            <Bar className="w-[88%]" />
            <Bar className="w-[94%]" />
            <Bar className="w-[70%]" />
          </div>
        </div>
      ))}
    </div>
  )
}

const BODIES = {
  eli5: <TextSkeleton />,
  mindmap: <DiagramSkeleton />,
  socratic: <ChatSkeleton />,
  rap: <LyricSkeleton />,
}

function Bar({ className = '' }) {
  return <span className={`skeleton block h-3.5 ${className}`} />
}
