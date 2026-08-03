import { Brain } from 'lucide-react'

/** Shown before the first transformation — line art at 30% opacity, one line of copy. */
export default function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center rounded-card border border-dashed border-line px-6 py-20 text-center">
      <Brain size={40} strokeWidth={1} className="text-secondary opacity-30" aria-hidden="true" />
      <p className="mt-4 text-body text-secondary">Your transformation will appear here</p>
    </div>
  )
}
