import { describe, expect, it } from 'vitest'
import type { SimMetrics } from '../types'
import { recovery } from './recovery'

const base = { impact_score: 0.455, impact_hours: 0, recovered_at: null, final_time: 0 } as unknown as SimMetrics

describe('recovery card', () => {
  it('is orange, not green, when service is not restored', () => {
    const r = recovery(base)
    expect(r.value).toBe('Not restored')
    expect(r.tone).toBe('text-warn')
  })
  it('is green when service returns to baseline', () => {
    const r = recovery({ ...base, recovered_at: 8, final_time: 8, impact_hours: 2.73 })
    expect(r.value).toContain('8')
    expect(r.tone).toBe('text-ok')
    expect(r.sub).toContain('2.73')
  })
  it('is green when nothing was lost', () => {
    expect(recovery({ ...base, impact_score: 0 })).toMatchObject({ value: 'No loss', tone: 'text-ok' })
  })
})
