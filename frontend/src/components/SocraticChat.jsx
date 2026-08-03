/**
 * Socratic dialogue. Teacher sits left on #1f1f22; the student answers on the
 * right using the accent. Avatars are 18px initial circles.
 */
export default function SocraticChat({ dialogue = [] }) {
  return (
    <div className="space-y-4">
      {dialogue.map((message, index) => {
        const isStudent = message.role === 'student'
        return (
          <div
            key={index}
            className={`flex items-start gap-2.5 ${isStudent ? 'flex-row-reverse' : ''}`}
          >
            <Avatar role={message.role} />
            <div
              className={[
                'max-w-[85%] rounded-card px-4 py-2.5 text-body',
                isStudent ? 'bg-accent text-white' : 'bg-elevated text-primary',
              ].join(' ')}
            >
              {message.content}
            </div>
          </div>
        )
      })}
    </div>
  )
}

function Avatar({ role }) {
  const isStudent = role === 'student'
  return (
    <span
      title={isStudent ? 'Student' : 'Teacher'}
      className={[
        'mt-1 flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full',
        'text-[10px] font-medium leading-none',
        isStudent ? 'bg-accent text-white' : 'border border-line bg-elevated text-secondary',
      ].join(' ')}
      aria-hidden="true"
    >
      {isStudent ? 'S' : 'T'}
    </span>
  )
}
