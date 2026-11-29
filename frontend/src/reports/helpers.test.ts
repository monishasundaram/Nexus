import { describe, expect, it } from 'vitest'
import type { ComparisonSummary } from '../types'
import { compatibleComparisons, explainBody, formatBytes, refLabel, type AskState } from './helpers'

const base: AskState = { nodeId: null, comparisonId: null, question: '', useAi: false }

describe('formatBytes', () => {
  it('uses sensible units', () => {
    expect(formatBytes(null)).toBe('file missing')
    expect(formatBytes(512)).toBe('512 B')
    expect(formatBytes(1536)).toBe('1.5 KB')
    expect(formatBytes(5 * 1024 * 1024)).toBe('5.0 MB')
  })
})

describe('explainBody', () => {
  it('builds simple requests', () => {
    expect(explainBody('summary', base)).toEqual({ body: { kind: 'summary', use_ai: false }, error: null })
    expect(explainBody('limitations', { ...base, useAi: true }).body).toEqual({ kind: 'limitations', use_ai: true })
  })

  it('needs a node for node explanations', () => {
    expect(explainBody('node', base)).toEqual({ body: null, error: 'Choose a node first.' })
    expect(explainBody('node', { ...base, nodeId: 4 }).body).toEqual({ kind: 'node', node_id: 4, use_ai: false })
    expect(explainBody('node', { ...base, nodeId: 0 }).body?.node_id).toBe(0)      // id 0 is a valid choice, not "nothing"
  })

  it('needs a comparison for comparison explanations', () => {
    expect(explainBody('compare', base).error).toMatch(/Choose a comparison/)
    expect(explainBody('compare', { ...base, comparisonId: 9 }).body).toEqual({ kind: 'compare', comparison_id: 9, use_ai: false })
  })

  it('checks free-text questions', () => {
    expect(explainBody('question', { ...base, question: '   ' }).error).toBe('Type a question.')
    expect(explainBody('question', { ...base, question: 'x'.repeat(501) }).error).toMatch(/under 500/)
    expect(explainBody('question', { ...base, question: '  Why?  ' }).body).toEqual({ kind: 'question', question: 'Why?', use_ai: true })
  })
})

describe('compatibleComparisons', () => {
  const all: ComparisonSummary[] = [
    { id: 1, created_at: '', simulation_ids: [1, 2], labels: ['a', 'b'], available: true },
    { id: 2, created_at: '', simulation_ids: [2, 3], labels: ['b', 'c'], available: true },
    { id: 3, created_at: '', simulation_ids: [1, 3], labels: ['a', 'c'], available: false },
  ]
  it('keeps only usable comparisons that include the simulation', () => {
    expect(compatibleComparisons(all, 1).map((c) => c.id)).toEqual([1])
    expect(compatibleComparisons(all, 3).map((c) => c.id)).toEqual([2])
    expect(compatibleComparisons(all, 9)).toEqual([])
  })
})

describe('refLabel', () => {
  it('formats citations', () => {
    expect(refLabel(['F3', 'F7'])).toBe('[F3, F7]')
    expect(refLabel([])).toBe('')
  })
})
