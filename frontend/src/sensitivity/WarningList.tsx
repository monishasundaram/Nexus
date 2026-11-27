import type { SimWarning } from '../types'

const TONE = { error: 'border-danger/50 bg-danger/10 text-red-200', warning: 'border-warn/50 bg-warn/10 text-amber-200',
  info: 'border-white/15 bg-white/5 text-slate-300' } as const

export default function WarningList({ warnings }: { warnings: SimWarning[] }) {
  if (warnings.length === 0) return null
  return (
    <ul className="space-y-1.5">
      {warnings.map((w, i) => (
        <li key={i} className={`rounded-md border px-2 py-1.5 text-xs ${TONE[w.level]}`}>
          <span className="font-medium uppercase">{w.level}</span> · <span className="text-slate-400">{w.source}</span> · {w.message}
        </li>
      ))}
    </ul>
  )
}
