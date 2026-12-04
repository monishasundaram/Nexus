import { describe, expect, it } from 'vitest'
import type { Comparison, NodeDiffRow, Snapshot } from '../types'
import { buildDiffGraph, DIFF_COLORS, EDGE, statusOf } from './diffGraph'
import { chartRows, deltaTone, fmtLevel, fmtMetric, seriesTextColor, shortLabel } from './format'

const comparison = {
  simulations: [{ id: 3, scenario_version: 1 }, { id: 7, scenario_version: 2 }],
  metrics: [
    { key: 'impact_score', values: [0.455, 0.0649] }, { key: 'adjusted_score', values: [0.455, 0.1274] },
    { key: 'failed_nodes', values: [1, 1] }, { key: 'degraded_nodes', values: [13, null] },
  ],
} as unknown as Comparison

describe('format helpers', () => {
  it('formats metric cells', () => {
    expect(fmtMetric('impact_score', 0.45522)).toBe('0.455')
    expect(fmtMetric('weighted_loss', 7.010386)).toBe('7.01')
    expect(fmtMetric('affected_nodes', 14)).toBe('14')
    expect(fmtMetric('recovered_at', null)).toBe('not restored')
    expect(fmtMetric('degraded_nodes', null)).toBe('—')
  })
  it('builds short labels and chart rows (missing values become 0)', () => {
    expect(shortLabel(comparison, 1)).toBe('#7 v2')
    expect(chartRows(comparison)).toEqual([
      { name: '#3 v1', raw: 0.455, adjusted: 0.455, failed: 1, degraded: 13 },
      { name: '#7 v2', raw: 0.0649, adjusted: 0.1274, failed: 1, degraded: 0 },
    ])
  })
  it('formats levels and tones', () => {
    expect(fmtLevel(0.405)).toBe('41%')
    expect(fmtLevel(null)).toBe('—')
    expect(deltaTone(0.3)).toBe('text-ok')
    expect(deltaTone(-0.3)).toBe('text-red-400')
    expect(deltaTone(0)).toBe('text-slate-300')
  })
})

describe('statusOf', () => {
  it('classifies a node against the reference', () => {
    expect(statusOf(0.4, 1)).toBe('better')
    expect(statusOf(1, 0.4)).toBe('worse')
    expect(statusOf(0.5, 0.5)).toBe('same')
    expect(statusOf(null, 1)).toBe('new')
  })
})

describe('buildDiffGraph', () => {
  const snap = {
    nodes: [
      { id: 1, name: 'Grid', category: 'electricity', pos_x: 0, pos_y: 0 },
      { id: 2, name: 'Hall', category: 'building', pos_x: 200, pos_y: 0 },
      { id: 3, name: 'Gen', category: 'electricity', pos_x: 0, pos_y: 200, added: true },
    ],
    edges: [
      { id: 10, source_id: 1, destination_id: 2, relationship_type: 'required', strength: 1 },
      { id: 11, source_id: 3, destination_id: 2, relationship_type: 'backup', strength: 1, added: true },
      { id: 12, source_id: 3, destination_id: 99, relationship_type: 'backup', strength: 1 },
    ],
  } as unknown as Snapshot
  const rows = [
    { node_id: 1, levels: [0, 0] }, { node_id: 2, levels: [0, 1] }, { node_id: 3, levels: [null, 1] },
  ] as unknown as NodeDiffRow[]

  it('marks improved, unchanged and new nodes', () => {
    const g = buildDiffGraph(snap, rows, 0, 1, false)
    expect(g.nodes.map((n) => n.data.status)).toEqual(['same', 'better', 'new'])
    expect(g.nodes[2].data.added).toBe(true)
    expect(DIFF_COLORS.better).toBe('#16A34A')
  })
  it('dims only unchanged nodes when asked', () => {
    expect(buildDiffGraph(snap, rows, 0, 1, true).nodes.map((n) => n.data.dim)).toEqual([true, false, false])
    expect(buildDiffGraph(snap, rows, 0, 1, false).nodes.some((n) => n.data.dim)).toBe(false)
  })
  it('highlights added connections and skips edges to unknown nodes', () => {
    const g = buildDiffGraph(snap, rows, 0, 1, false)
    expect(g.edges.map((e) => e.id)).toEqual(['10', '11'])
    expect(g.edges[1].style?.stroke).toBe(EDGE.added)
    expect(g.edges[0].style?.stroke).toBe(EDGE.base)
  })
})
describe('series text colours', () => {
  it('have enough contrast on the dark card background for readable text', () => {
    const lum = (hex: string) => {
      const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
      return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    }
    const ratio = (a: string, b: string) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05)
    for (let i = 0; i < 6; i++) expect(ratio(seriesTextColor(i), '#FFFFFF')).toBeGreaterThanOrEqual(4.5)   // WCAG AA for normal text
  })
})
