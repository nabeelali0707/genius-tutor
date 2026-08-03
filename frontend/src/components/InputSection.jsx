import { MAX_WORDS, countWords } from '../constants'

/**
 * The concept input. Four rows, vertical resize only, and a live word counter
 * that mirrors the backend's 500-word limit. Focus is a 1px border colour
 * change — no ring, no glow.
 */
export default function InputSection({ value, onChange, onSubmitShortcut, textareaRef }) {
  const words = countWords(value)
  const overLimit = words > MAX_WORDS

  const handleKeyDown = (event) => {
    // Ctrl/Cmd + Enter re-runs the active mode.
    if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
      event.preventDefault()
      onSubmitShortcut?.()
    }
  }

  return (
    <section aria-labelledby="concept-label">
      <label
        id="concept-label"
        htmlFor="concept"
        className="mb-2 block text-caption text-secondary"
      >
        Concept
      </label>

      <textarea
        id="concept"
        ref={textareaRef}
        rows={4}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Paste any complex concept…"
        spellCheck="false"
        aria-describedby="concept-counter"
        aria-invalid={overLimit || undefined}
        className="w-full resize-y rounded-card border border-line bg-surface px-4 py-3 text-body
                   text-primary placeholder:text-secondary/70 transition-colors duration-150 ease-out
                   focus:border-accent-hover focus:outline-none"
      />

      <div className="mt-2 flex items-center justify-between text-caption text-secondary">
        <span>Choose a mode below to transform it.</span>
        <span id="concept-counter" className={overLimit ? 'text-primary' : undefined}>
          {words} / {MAX_WORDS} words
        </span>
      </div>
    </section>
  )
}
