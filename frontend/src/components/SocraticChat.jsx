import { useCallback, useEffect, useRef, useState } from 'react'
import { AlertCircle, Loader2, Plus } from 'lucide-react'
import { continueDialogue } from '../api'

/**
 * The Socrates/Theaetetus debate. Socrates sits left on #1f1f22; Theaetetus
 * answers on the right using the accent. Avatars are 18px initial circles.
 *
 * This component owns the dialogue once it is on screen: "Continue the debate"
 * asks the backend for more exchanges and grows the conversation in place.
 * `onDialogueChange` reports the extended dialogue upward so the card's copy
 * button stays in sync with what is actually rendered.
 */
export default function SocraticChat({ dialogue: initialDialogue = [], concept, onDialogueChange }) {
  const [dialogue, setDialogue] = useState(initialDialogue)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const abortRef = useRef(null)
  const previousInitial = useRef(initialDialogue)

  // A fresh generation replaces the conversation outright; a re-render with the
  // same prop must not discard turns the user has already added.
  useEffect(() => {
    if (previousInitial.current !== initialDialogue) {
      previousInitial.current = initialDialogue
      setDialogue(initialDialogue)
      setError(null)
      abortRef.current?.abort()
      setLoading(false)
    }
  }, [initialDialogue])

  useEffect(() => () => abortRef.current?.abort(), [])

  const handleContinue = useCallback(async () => {
    if (loading || !dialogue.length) return

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setLoading(true)
    setError(null)

    try {
      const payload = await continueDialogue(concept, dialogue, controller.signal)
      if (controller.signal.aborted) return

      const extended = payload?.data?.dialogue
      if (!Array.isArray(extended) || extended.length <= dialogue.length) {
        // The backend returns the dialogue unchanged when it could not extend it.
        setError('The debate could not be extended right now. Try again.')
        return
      }

      setDialogue(() => extended)
      onDialogueChange?.(extended)
    } catch (err) {
      if (err.name === 'AbortError' || controller.signal.aborted) return
      setError(err.message)
    } finally {
      if (!controller.signal.aborted) setLoading(false)
    }
  }, [concept, dialogue, loading, onDialogueChange])

  return (
    <div>
      <div className="space-y-4">
        {dialogue.map((message, index) => {
          const isTheaetetus = message.role === 'theaetetus'
          return (
            <div
              key={index}
              className={`flex items-start gap-2.5 ${isTheaetetus ? 'flex-row-reverse' : ''}`}
            >
              <Avatar role={message.role} />
              <div
                className={[
                  'max-w-[85%] rounded-card px-4 py-2.5 text-body',
                  isTheaetetus ? 'bg-accent text-white' : 'bg-elevated text-primary',
                ].join(' ')}
              >
                {message.content}
              </div>
            </div>
          )
        })}
      </div>

      {error && (
        <p className="mt-4 flex items-start gap-2 text-caption text-secondary">
          <AlertCircle size={14} strokeWidth={1.75} className="mt-0.5 shrink-0" aria-hidden="true" />
          {error}
        </p>
      )}

      <div className="mt-6 border-t border-line pt-4">
        <button
          type="button"
          onClick={handleContinue}
          disabled={loading || !dialogue.length}
          aria-busy={loading || undefined}
          className="control h-9 w-full px-3 text-caption font-medium sm:w-auto"
        >
          {loading ? (
            <>
              <Loader2 size={15} strokeWidth={1.75} className="animate-spin" aria-hidden="true" />
              Continuing…
            </>
          ) : (
            <>
              <Plus size={15} strokeWidth={1.75} aria-hidden="true" />
              Continue the debate
            </>
          )}
        </button>
      </div>
    </div>
  )
}

function Avatar({ role }) {
  const isTheaetetus = role === 'theaetetus'
  return (
    <span
      title={isTheaetetus ? 'Theaetetus' : 'Socrates'}
      className={[
        'mt-1 flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full',
        'text-[10px] font-medium leading-none',
        isTheaetetus ? 'bg-accent text-white' : 'border border-line bg-elevated text-secondary',
      ].join(' ')}
      aria-hidden="true"
    >
      {isTheaetetus ? 'T' : 'S'}
    </span>
  )
}
