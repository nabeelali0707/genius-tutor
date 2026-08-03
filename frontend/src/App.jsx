import { useCallback, useEffect, useRef, useState } from 'react'
import { AlertCircle, RotateCcw } from 'lucide-react'

import { transform } from './api'
import { MAX_WORDS, MODE_TITLES, countWords } from './constants'

import Header from './components/Header'
import InputSection from './components/InputSection'
import ModeSelector from './components/ModeSelector'
import OutputCard, { Eli5Content } from './components/OutputCard'
import MindMapViewer from './components/MindMapViewer'
import SocraticChat from './components/SocraticChat'
import RapBattle from './components/RapBattle'
import EmptyState from './components/EmptyState'
import SkeletonLoader from './components/SkeletonLoader'
import CopyButton from './components/CopyButton'

/**
 * Genius Tutor — single page.
 *
 * There is no submit button: picking a mode runs the transformation. Selecting
 * a different mode aborts whatever is in flight, so rapid switching never
 * renders a stale answer.
 */
export default function App() {
  const [text, setText] = useState('')
  const [mode, setMode] = useState(null)
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null) // { mode, data, fallback_used }
  const [error, setError] = useState(null)

  const abortRef = useRef(null)
  const textareaRef = useRef(null)

  const words = countWords(text)
  const canRun = words > 0 && words <= MAX_WORDS

  useEffect(() => {
    textareaRef.current?.focus()
    return () => abortRef.current?.abort()
  }, [])

  const run = useCallback(
    async (nextMode) => {
      if (!canRun || !nextMode) return

      abortRef.current?.abort()
      const controller = new AbortController()
      abortRef.current = controller

      setMode(nextMode)
      setStatus('loading')
      setResult(null)
      setError(null)

      try {
        const payload = await transform(text, nextMode, controller.signal)
        if (controller.signal.aborted) return

        // The backend reports total failure in the body, not the status code.
        if (payload?.error) {
          setError(payload.error)
          setStatus('error')
          return
        }

        setResult(payload)
        setStatus('success')
      } catch (err) {
        if (err.name === 'AbortError' || controller.signal.aborted) return
        setError(err.message)
        setStatus('error')
      }
    },
    [text, canRun]
  )

  /** Ctrl/Cmd + Enter re-runs the current mode (or ELI5 if none is picked yet). */
  const rerun = useCallback(() => run(mode ?? 'eli5'), [run, mode])

  return (
    <div className="min-h-screen bg-base">
      <div className="mx-auto flex max-w-content flex-col gap-8 px-6 py-6 sm:py-10">
        <Header />

        <main className="flex flex-col gap-8">
          <div className="flex flex-col gap-4">
            <h1 className="text-h1 text-primary">Understand anything, four ways.</h1>

            <InputSection
              value={text}
              onChange={setText}
              onSubmitShortcut={rerun}
              textareaRef={textareaRef}
            />

            <ModeSelector
              active={mode}
              onSelect={run}
              disabled={!canRun}
              loading={status === 'loading'}
            />

            {words > MAX_WORDS && (
              <p className="text-caption text-secondary">
                That is {words - MAX_WORDS} words over the {MAX_WORDS}-word limit. Trim it to
                continue.
              </p>
            )}
          </div>

          <section aria-live="polite" aria-atomic="false">
            {status === 'idle' && <EmptyState />}
            {status === 'loading' && <SkeletonLoader mode={mode} />}
            {status === 'error' && <ErrorCard message={error} onRetry={rerun} />}
            {status === 'success' && result && <Result result={result} />}
          </section>
        </main>

        <footer className="pt-2 text-caption text-secondary">
          Genius Tutor — one concept, four ways of seeing it.
        </footer>
      </div>
    </div>
  )
}

/** Picks the renderer for the returned mode and gives it a copyable plain-text form. */
function Result({ result }) {
  const { mode, data, fallback_used: fallbackUsed = false } = result
  const title = MODE_TITLES[mode] ?? 'Result'

  if (mode === 'mindmap') {
    return <MindMapViewer code={data.mermaid_code} fallbackUsed={fallbackUsed} />
  }

  if (mode === 'socratic') {
    return (
      <OutputCard
        title={title}
        fallbackUsed={fallbackUsed}
        actions={<CopyButton text={dialogueToText(data.dialogue)} />}
      >
        <SocraticChat dialogue={data.dialogue ?? []} />
      </OutputCard>
    )
  }

  if (mode === 'rap') {
    return (
      <OutputCard
        title={title}
        fallbackUsed={fallbackUsed}
        actions={<CopyButton text={versesToText(data.verses)} />}
      >
        <RapBattle verses={data.verses ?? []} />
      </OutputCard>
    )
  }

  return (
    <OutputCard
      title={title}
      fallbackUsed={fallbackUsed}
      actions={<CopyButton text={`${data.explanation}\n\nAnalogy: ${data.analogy}`} />}
    >
      <Eli5Content data={data} />
    </OutputCard>
  )
}

function ErrorCard({ message, onRetry }) {
  return (
    <article className="card animate-fade-in p-6">
      <div className="flex items-start gap-3">
        <AlertCircle
          size={16}
          strokeWidth={1.75}
          className="mt-0.5 shrink-0 text-secondary"
          aria-hidden="true"
        />
        <div className="flex-1">
          <p className="text-body text-primary">Something went wrong</p>
          <p className="mt-1 text-caption text-secondary">{message}</p>
          <button type="button" onClick={onRetry} className="control mt-4 h-8 px-3 text-caption font-medium">
            <RotateCcw size={14} strokeWidth={1.75} aria-hidden="true" />
            Try again
          </button>
        </div>
      </div>
    </article>
  )
}

const dialogueToText = (dialogue = []) =>
  dialogue.map((m) => `${m.role === 'student' ? 'Student' : 'Teacher'}: ${m.content}`).join('\n\n')

const versesToText = (verses = []) =>
  verses.map((v) => `${v.speaker}\n${v.lyrics.replace(/\s*\/\s*/g, '\n')}`).join('\n\n')
