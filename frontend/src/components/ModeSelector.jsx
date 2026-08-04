import { MODES } from '../constants'

/**
 * Four equal-width mode buttons. Clicking one *is* the submit action — there is
 * no Generate button by design. Disabled while the input is empty or over the
 * word limit.
 *
 * States (colour only, never scale or shadow):
 *   default  transparent / #a1a1aa / border #232326
 *   hover    #1f1f22 / #f4f4f5
 *   active   #71717a / white / border #71717a
 */
export default function ModeSelector({ active, onSelect, disabled, loading }) {
  return (
    <section aria-label="Transformation mode">
      {/* Five modes: a 2-column grid on phones (the last button spans the row)
          and one equal-width row from 640px up. */}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-5" role="group">
        {MODES.map(({ id, label, icon: Icon, title }) => {
          const isActive = active === id
          return (
            <button
              key={id}
              type="button"
              title={title}
              disabled={disabled}
              aria-pressed={isActive}
              aria-busy={loading && isActive ? true : undefined}
              onClick={() => onSelect(id)}
              className={[
                'flex h-10 w-full items-center justify-center gap-2 rounded-control border',
                'text-caption font-medium transition-colors duration-150 ease-out',
                'disabled:cursor-not-allowed disabled:opacity-40',
                'last:col-span-2 sm:last:col-span-1',
                isActive
                  ? 'border-accent bg-accent text-white'
                  : 'border-line bg-transparent text-secondary hover:bg-elevated hover:text-primary disabled:hover:bg-transparent disabled:hover:text-secondary',
              ].join(' ')}
            >
              <Icon size={15} strokeWidth={1.75} aria-hidden="true" />
              <span className="truncate">{label}</span>
            </button>
          )
        })}
      </div>
    </section>
  )
}
