import { describe, expect, it } from 'vitest'
import { statusView } from './systemStatus'

describe('statusView', () => {
  it('says it is checking before the first answer', () => {
    expect(statusView(null)).toEqual({ tone: 'checking', text: 'Checking backend' })
  })
  it('reports a failed call as offline, never as online', () => {
    expect(statusView('error')).toEqual({ tone: 'down', text: 'Backend offline' })
  })
  it('reports exactly what the health call returned', () => {
    expect(statusView({ status: 'ok', database: 'connected', model_version: '1.0.0' })).toEqual({
      tone: 'ok', text: 'Backend online · database connected · model 1.0.0' })
    const bad = statusView({ status: 'ok', database: 'error', model_version: '1.0.0' })
    expect(bad.tone).toBe('warn')
    expect(bad.text).toContain('database problem')
  })
})
