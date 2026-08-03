import { useEffect, useRef, useState } from 'react'
import { HelpCircle, Zap } from 'lucide-react'

/**
 * App header: monochrome mark + wordmark on the left, a "?" that reveals a
 * short how-it-works panel on the right. Nothing else lives up here.
 */
export default function Header() {
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)

  // Close the panel on outside click or Escape.
  useEffect(() => {
    if (!open) return
    const onPointerDown = (event) => {
      if (!wrapRef.current?.contains(event.target)) setOpen(false)
    }
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  return (
    <header className="flex items-center justify-between">
      <div className="flex items-center gap-2.5">
        <Zap size={18} strokeWidth={1.75} className="text-secondary" aria-hidden="true" />
        <span className="font-medium text-secondary">Genius Tutor</span>
      </div>

      <div ref={wrapRef} className="relative">
        <button
          type="button"
          className="control h-8 w-8"
          aria-label="How it works"
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
        >
          <HelpCircle size={16} strokeWidth={1.75} aria-hidden="true" />
        </button>

        {open && (
          <div
            role="dialog"
            aria-label="How it works"
            className="card absolute right-0 top-10 z-20 w-72 animate-fade-in p-4 text-caption text-secondary"
          >
            <p className="mb-2 font-medium text-primary">How it works</p>
            <ol className="list-inside list-decimal space-y-1.5">
              <li>Paste a concept you want to understand.</li>
              <li>Pick a mode — it runs immediately, no submit button.</li>
              <li>Switch modes any time to see the same idea another way.</li>
            </ol>
            <p className="mt-3 border-t border-line pt-3">
              Press <kbd className="rounded border border-line px-1 py-0.5 text-primary">Ctrl</kbd>
              {' + '}
              <kbd className="rounded border border-line px-1 py-0.5 text-primary">Enter</kbd> to
              re-run the current mode.
            </p>
          </div>
        )}
      </div>
    </header>
  )
}
