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
 * @param {string} mode   One of: eli5 | mindmap | socratic | rap.
 * @param {AbortSignal} [signal]  Aborts an in-flight request when the user picks another mode.
 * @returns {Promise<{mode?: string, data?: object, error?: string, fallback_used?: boolean}>}
 */
export async function transform(text, mode, signal) {
  let response
  try {
    response = await fetch(`${API_BASE}/transform`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, mode }),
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
