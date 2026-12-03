import type { SimMetrics } from '../types'
import { hours } from './format'

export interface RecoveryView {
  value: string
  sub: string
  tone: 'text-ok' | 'text-warn'
}

/** What the "Recovery" card says. Green only when nothing was lost or service really returns; orange when it does not. */
export function recovery(m: SimMetrics): RecoveryView {
  if (m.impact_score === 0) return { value: 'No loss', sub: 'Nothing lost service at the peak step.', tone: 'text-ok' }
  const hoursText = `Impact-hours: ${m.impact_hours} (score × hours, up to the last event change).`
  if (m.recovered_at !== null)
    return { value: `At ${hours(m.recovered_at)}`, sub: `Service returns to baseline. ${hoursText}`, tone: 'text-ok' }
  return { value: 'Not restored', sub: `Still impacted at the last event change (t=${hours(m.final_time)}). ${hoursText}`, tone: 'text-warn' }
}
