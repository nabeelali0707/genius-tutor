/**
 * Thin client for the Genius Tutor FastAPI backend.
 *
 * The backend never 500s on purpose: it either returns
 *   { mode, data, fallback_used }  — success (possibly from the fallback cache)
 * or
 *   { error, fallback_used }       — nothing at all could be produced.
 * Both arrive with HTTP 200, so the caller inspects the payload, not the status.
 */

const API_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')

const NETWORK_ERROR = 'Could not reach the server. Is the backend running on ' + API_BASE + '?'

/**
 * POST /transform
 *
 * @param {string} text   The concept to transform.
 * @param {string} mode   One of: eli5 | mindmap | socratic | rap | feynman.
 * @param {AbortSignal} [signal]  Aborts an in-flight request when the user picks another mode.
 * @param {{userExplanation?: string}} [options]  `userExplanation` is required by mode=feynman.
 * @returns {Promise<{mode?: string, data?: object, error?: string, fallback_used?: boolean}>}
 */
export async function transform(text, mode, signal, { userExplanation } = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}/transform`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        mode,
        // Only mode=feynman carries a second input; omit it everywhere else.
        ...(userExplanation ? { user_explanation: userExplanation } : {}),
      }),
      signal,
    })
  } catch (err) {
    if (err.name === 'AbortError') throw err
    throw new Error(NETWORK_ERROR)
  }

  // 422 is FastAPI's validation envelope (empty text, over the word limit, bad mode).
  if (response.status === 422) {
    const body = await response.json().catch(() => null)
    throw new Error(firstValidationMessage(body) || 'That input was rejected by the server.')
  }

  if (!response.ok) {
    throw new Error(`Server responded with ${response.status}. Please try again.`)
  }

  return response.json()
}

/**
 * POST /transform/continue
 *
 * Extends an in-progress Socratic dialogue. The response carries the *whole*
 * conversation (existing turns plus the new ones), so the caller replaces its
 * dialogue state rather than appending the payload verbatim.
 *
 * @param {string} concept  The concept the debate is about.
 * @param {Array<{role: string, content: string}>} existingDialogue  Turns so far.
 * @param {AbortSignal} [signal]
 */
export async function continueDialogue(concept, existingDialogue, signal) {
  let response
  try {
    response = await fetch(`${API_BASE}/transform/continue`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ concept, existing_dialogue: existingDialogue }),
      signal,
    })
  } catch (err) {
    if (err.name === 'AbortError') throw err
    throw new Error(NETWORK_ERROR)
  }

  if (response.status === 422) {
    const body = await response.json().catch(() => null)
    throw new Error(firstValidationMessage(body) || 'That dialogue was rejected by the server.')
  }

  if (!response.ok) {
    throw new Error(`Server responded with ${response.status}. Please try again.`)
  }

  return response.json()
}

/** Pulls a readable sentence out of FastAPI's `detail` array. */
function firstValidationMessage(body) {
  const detail = body?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    // Pydantic prefixes messages with "Value error, " — strip it for display.
    return String(detail[0].msg || '').replace(/^Value error,\s*/i, '')
  }
  return null
}
