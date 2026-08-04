import { useCallback, useEffect, useRef, useState } from 'react'
import { AlertCircle, Check, MessageSquareQuote, RotateCcw } from 'lucide-react'

import { transform } from '../api'
import { MAX_WORDS, countWords } from '../constants'
import OutputCard from './OutputCard'

/**
 * Feynman Check — the reverse mode. The user explains the concept in their own
 * words and the model grades it: score, what landed, what is missing, and one
 * follow-up question aimed at the weakest point.
 *
 * This mode owns its request because it needs a second input, so unlike the
 * other four it does not fire the moment its mode button is clicked.
 */
export default function FeynmanCheck({ concept }) {
  const [explanation, setExplanation] = useState('')
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const abortRef = useRef(null)
  useEffect(() => () => abortRef.current?.abort(), [])

  const words = countWords(explanation)
  const overLimit = words > MAX_WORDS
  const canSubmit = words > 0 && !overLimit && Boolean(concept?.trim())

  const submit = useCallback(async () => {
    if (!canSubmit) return

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setStatus('loading')
    setResult(null)
    setError(null)

    try {
      const payload = await transform(concept, 'feynman', controller.signal, {
        userExplanation: explanation,
      })
      if (controller.signal.aborted) return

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
  }, [canSubmit, concept, explanation])

  const handleKeyDown = (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
      event.preventDefault()
      submit()
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div>
        <label htmlFor="explanation" className="mb-2 block text-caption text-secondary">
          Your explanation
        </label>

        <textarea
          id="explanation"
          rows={6}
          value={explanation}
          onChange={(event) => setExplanation(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Explain the concept in your own words, as simply as possible. Imagine you’re teaching it to a 12-year-old."
          aria-describedby="explanation-counter"
          aria-invalid={overLimit || undefined}
          className="w-full resize-y rounded-card border border-line bg-surface px-4 py-3 text-body
                     text-primary placeholder:text-secondary/70 transition-colors duration-150 ease-out
                     focus:border-accent-hover focus:outline-none"
        />

        <div className="mt-2 flex items-center justify-between gap-3 text-caption text-secondary">
          <span>
            {concept?.trim()
              ? 'Graded against the concept above.'
              : 'Add a concept above to grade against.'}
          </span>
          <span id="explanation-counter" className={overLimit ? 'text-primary' : undefined}>
            {words} / {MAX_WORDS} words
          </span>
        </div>
      </div>

      <div>
        <button
          type="button"
          onClick={submit}
          disabled={!canSubmit || status === 'loading'}
          aria-busy={status === 'loading' || undefined}
          className={[
            'flex h-10 w-full items-center justify-center gap-2 rounded-control border',
            'text-caption font-medium transition-colors duration-150 ease-out sm:w-auto sm:px-5',
            'disabled:cursor-not-allowed disabled:opacity-40',
            status === 'loading'
              ? 'border-accent bg-accent text-white'
              : 'border-line bg-transparent text-secondary hover:bg-elevated hover:text-primary disabled:hover:bg-transparent disabled:hover:text-secondary',
          ].join(' ')}
        >
          {status === 'loading' ? 'Checking…' : 'Check My Understanding'}
        </button>
      </div>

      {status === 'loading' && <FeynmanSkeleton />}
      {status === 'error' && <FeynmanError message={error} onRetry={submit} />}
      {status === 'success' && result && (
        <FeynmanReport data={result.data} fallbackUsed={result.fallback_used} />
      )}
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/* Report                                                                      */
/* -------------------------------------------------------------------------- */
function FeynmanReport({ data, fallbackUsed }) {
  const correctPoints = data?.correct_points ?? []
  const gaps = data?.gaps ?? []

  return (
    <OutputCard title="Feynman Check" fallbackUsed={fallbackUsed}>
      <div className="flex flex-col gap-6">
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-center sm:gap-6">
          <ScoreRing score={data?.score ?? 0} />
          <p className="text-center text-body text-secondary sm:text-left">
            {scoreVerdict(data?.score ?? 0)}
          </p>
        </div>

        {correctPoints.length > 0 && (
          <Section title="What you got right">
            {correctPoints.map((point, index) => (
              <li key={index} className="flex items-start gap-2.5">
                <Check
                  size={15}
                  strokeWidth={2}
                  className="mt-0.5 shrink-0 text-primary"
                  aria-hidden="true"
                />
                <span className="text-body text-primary">{point}</span>
              </li>
            ))}
          </Section>
        )}

        {gaps.length > 0 && (
          <Section title="What’s missing">
            {gaps.map((gap, index) => (
              <li key={index} className="flex items-start gap-2.5">
                <AlertCircle
                  size={15}
                  strokeWidth={1.75}
                  className="mt-0.5 shrink-0 text-secondary"
                  aria-hidden="true"
                />
                <span className="text-body text-secondary">{gap}</span>
              </li>
            ))}
          </Section>
        )}

        {data?.follow_up_question && (
          <div className="rounded-card border border-line bg-elevated p-4">
            <p className="mb-2 flex items-center gap-2 text-caption uppercase tracking-wide text-secondary">
              <MessageSquareQuote size={14} strokeWidth={1.75} aria-hidden="true" />
              Follow-up question
            </p>
            <p className="text-body italic text-primary">{data.follow_up_question}</p>
          </div>
        )}
      </div>
    </OutputCard>
  )
}

function Section({ title, children }) {
  return (
    <div>
      <p className="mb-3 text-caption uppercase tracking-wide text-secondary">{title}</p>
      <ul className="space-y-2.5">{children}</ul>
    </div>
  )
}

/**
 * Score ring. Track is the muted accent, progress steps from secondary to
 * primary as the score climbs — no gradients, no glow.
 */
function ScoreRing({ score }) {
  const RADIUS = 42
  const CIRCUMFERENCE = 2 * Math.PI * RADIUS
  const safeScore = Math.max(0, Math.min(100, Math.round(Number(score) || 0)))
  const offset = CIRCUMFERENCE * (1 - safeScore / 100)

  // Stepped, not interpolated: three flat values keep it inside the palette.
  const stroke = safeScore >= 70 ? '#f4f4f5' : safeScore >= 40 ? '#d4d4d8' : '#a1a1aa'

  return (
    <div className="relative h-28 w-28 shrink-0">
      <svg
        viewBox="0 0 100 100"
        className="h-full w-full -rotate-90"
        role="img"
        aria-label={`Score ${safeScore} out of 100`}
      >
        <circle cx="50" cy="50" r={RADIUS} fill="none" stroke="#71717a" strokeWidth="6" />
        <circle
          cx="50"
          cy="50"
          r={RADIUS}
          fill="none"
          stroke={stroke}
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 600ms ease-out' }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-h1 font-semibold leading-none text-primary">{safeScore}</span>
        <span className="mt-1 text-caption text-secondary">/ 100</span>
      </div>
    </div>
  )
}

function scoreVerdict(score) {
  if (score >= 85) return 'A clear, complete explanation — you could teach this.'
  if (score >= 70) return 'Solid understanding with a few edges left to sharpen.'
  if (score >= 40) return 'The core idea is there, but some important pieces are missing.'
  return 'Worth another pass — the explanation misses most of the concept.'
}

/* -------------------------------------------------------------------------- */
/* Loading + error                                                             */
/* -------------------------------------------------------------------------- */
function FeynmanSkeleton() {
  return (
    <article className="card animate-fade-in overflow-hidden" aria-busy="true" aria-live="polite">
      <div className="flex items-center justify-between border-b border-line px-6 py-3">
        <span className="text-h2 text-secondary">Feynman Check</span>
      </div>
      <div className="flex flex-col gap-6 p-6">
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:gap-6">
          <span className="skeleton h-28 w-28 shrink-0 rounded-full" />
          <span className="skeleton h-3.5 w-full max-w-[16rem]" />
        </div>
        <div className="space-y-2.5">
          <span className="skeleton block h-3 w-32" />
          <span className="skeleton block h-3.5 w-full" />
          <span className="skeleton block h-3.5 w-[88%]" />
        </div>
        <div className="space-y-2.5">
          <span className="skeleton block h-3 w-28" />
          <span className="skeleton block h-3.5 w-[94%]" />
          <span className="skeleton block h-3.5 w-[70%]" />
        </div>
      </div>
      <span className="sr-only">Checking your explanation…</span>
    </article>
  )
}

function FeynmanError({ message, onRetry }) {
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
          <button
            type="button"
            onClick={onRetry}
            className="control mt-4 h-8 px-3 text-caption font-medium"
          >
            <RotateCcw size={14} strokeWidth={1.75} aria-hidden="true" />
            Try again
          </button>
        </div>
      </div>
    </article>
  )
}
