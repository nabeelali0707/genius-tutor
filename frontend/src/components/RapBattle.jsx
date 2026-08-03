/**
 * Rap battle. Two columns split by a thin vertical rule; verses from the same
 * speaker are grouped under one heading. Below 640px the columns stack and the
 * rule becomes a horizontal divider.
 */
export default function RapBattle({ verses = [] }) {
  const groups = groupBySpeaker(verses)

  return (
    <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 sm:gap-0">
      {groups.map((group, index) => (
        <div
          key={group.speaker}
          className={[
            index > 0 ? 'border-t border-line pt-6 sm:border-t-0 sm:pt-0' : '',
            index > 0 ? 'sm:border-l sm:border-line sm:pl-6' : 'sm:pr-6',
          ].join(' ')}
        >
          <p className="mb-3 text-caption font-medium uppercase tracking-wide text-secondary">
            {group.speaker}
          </p>
          <div className="space-y-4">
            {group.lyrics.map((lyric, lyricIndex) => (
              <p key={lyricIndex} className="whitespace-pre-line text-body italic text-primary">
                {/* Verses use " / " as the line break marker. */}
                {lyric.replace(/\s*\/\s*/g, '\n')}
              </p>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

/**
 * Collapses the alternating verse list into (at most) two speaker columns.
 * Any extra speakers are folded into the second column so the layout holds.
 */
function groupBySpeaker(verses) {
  const order = []
  const bySpeaker = new Map()

  for (const verse of verses) {
    const speaker = verse.speaker || 'Verse'
    const key = order.length < 2 || bySpeaker.has(speaker) ? speaker : order[1]
    if (!bySpeaker.has(key)) {
      bySpeaker.set(key, [])
      order.push(key)
    }
    bySpeaker.get(key).push(verse.lyrics)
  }

  return order.map((speaker) => ({ speaker, lyrics: bySpeaker.get(speaker) }))
}
