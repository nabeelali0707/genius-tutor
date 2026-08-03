import { Baby, GitBranch, MessageSquare, Music } from 'lucide-react'

/** Hard limit enforced by the backend (`TransformRequest.text`). */
export const MAX_WORDS = 500

/**
 * The four transformation modes. `id` matches the backend `mode` literal
 * exactly — do not rename without changing `models/schemas.py`.
 */
export const MODES = [
  { id: 'eli5', label: 'ELI5', icon: Baby, title: 'Explain Like I’m 5' },
  { id: 'mindmap', label: 'Mind Map', icon: GitBranch, title: 'Mind Map' },
  { id: 'socratic', label: 'Socratic', icon: MessageSquare, title: 'Socratic Dialogue' },
  { id: 'rap', label: 'Rap Battle', icon: Music, title: 'Rap Battle' },
]

export const MODE_TITLES = Object.fromEntries(MODES.map((m) => [m.id, m.title]))

/** Counts words the same way the backend does (`len(text.split())`). */
export function countWords(text) {
  const trimmed = text.trim()
  return trimmed ? trimmed.split(/\s+/).length : 0
}
