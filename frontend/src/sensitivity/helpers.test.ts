import { describe, expect, it } from 'vitest'
import type { ParamCatalog, RunMetrics, SweepParamResult } from '../types'
import {
  baselineOf, buildMcBody, buildSweepBody, chartSeries, checkValue, defaultMetric, fillValues, histogramRows,
  levelChanges, linspace, makeMcRow, makeSweepRow, metricOptions, metricValue, parseValues, suggestRange,
  sweepRuns, targetOptions, unservedKeys,
} from './helpers'

const cat: ParamCatalog = {
  nodes: [
    { id: 1, name: 'Generator', category: 'electricity', capacity: 400, unit: 'kW', has_demand: false },
    { id: 2, name: 'Library', category: 'building', capacity: 0, unit: '', has_demand: true },
  ],
  edges: [{ id: 7, label: 'Generator -> Library', relationship_type: 'required', strength: 0.8 }],
  events: [
    { id: 3, label: 'Failure of Grid', event_type: 'failure', duration: null, can_vary_duration: true, pct: null, can_vary_pct: false },
    { id: 4, label: 'Recovery of Grid', event_type: 'recovery', duration: null, can_vary_duration: false, pct: null, can_vary_pct: false },
    { id: 5, label: 'Water -50%', event_type: 'resource_shortage', duration: 6, can_vary_duration: true, pct: 50, can_vary_pct: true },
  ],
  kinds: [],
}

describe('linspace and parseValues', () => {
  it('spaces values evenly and includes both ends', () => {
    expect(linspace(0, 1000, 5)).toEqual([0, 250, 500, 750, 1000])
    expect(linspace(0, 1, 4)).toEqual([0, 0.333333, 0.666667, 1])
    expect(linspace(5, 5, 1)).toEqual([5])
    expect(linspace(0, 10, 0)).toEqual([])
    expect(linspace(NaN, 10, 3)).toEqual([])
  })

  it('reads comma, space and semicolon separated numbers and drops duplicates', () => {
    expect(parseValues('0, 200 400;600,200')).toEqual({ values: [0, 200, 400, 600], error: null })
    expect(parseValues('  ')).toEqual({ values: [], error: null })
    expect(parseValues('1e3, -2.5').values).toEqual([1000, -2.5])
  })

  it('reports the first thing that is not a number', () => {
    expect(parseValues('1, abc, 3').error).toBe('“abc” is not a number')
    expect(parseValues('1, Infinity').error).toBe('“Infinity” is not a number')
  })
})

describe('checkValue mirrors the server', () => {
  it('accepts and rejects by kind', () => {
    expect(checkValue('capacity', 0)).toBeNull()
    expect(checkValue('capacity', -1)).toMatch(/outside/)
    expect(checkValue('strength', 1)).toBeNull()
    expect(checkValue('strength', 1.01)).toMatch(/outside 0 to 1/)
    expect(checkValue('demand_pct', 1001)).toMatch(/outside 0 to 1000/)
    expect(checkValue('event_pct', 0)).toMatch(/above 0/)
    expect(checkValue('event_pct', 100)).toBeNull()
    expect(checkValue('event_duration', 0)).toMatch(/above 0/)
  })
})

describe('targets and ranges', () => {
  it('lists only the targets that apply to each kind', () => {
    expect(targetOptions('capacity', cat).map((o) => o.id)).toEqual([1, 2])
    expect(targetOptions('demand_pct', cat).map((o) => o.id)).toEqual([2])
    expect(targetOptions('strength', cat)[0].label).toBe('Generator -> Library (required)')
    expect(targetOptions('event_duration', cat).map((o) => o.id)).toEqual([3, 5])   // not the recovery event
    expect(targetOptions('event_pct', cat).map((o) => o.id)).toEqual([5])
    expect(targetOptions('capacity', cat)[0].current).toBe('400 kW')
    expect(targetOptions('event_duration', cat)[0].current).toBe('the whole run')
  })

  it('finds the current value', () => {
    expect(baselineOf('capacity', 1, cat)).toBe(400)
    expect(baselineOf('demand_pct', 2, cat)).toBe(100)
    expect(baselineOf('strength', 7, cat)).toBe(0.8)
    expect(baselineOf('event_duration', 3, cat)).toBeNull()
    expect(baselineOf('event_pct', 5, cat)).toBe(50)
    expect(baselineOf('capacity', null, cat)).toBeNull()
  })

  it('suggests a range around the current value', () => {
    expect(suggestRange('capacity', 400)).toEqual({ from: 0, to: 800, steps: 5 })
    expect(suggestRange('capacity', 0)).toEqual({ from: 0, to: 100, steps: 5 })
    expect(suggestRange('event_duration', 6)).toEqual({ from: 3, to: 12, steps: 5 })
    expect(suggestRange('event_duration', null)).toEqual({ from: 1, to: 24, steps: 5 })
    expect(suggestRange('strength', 0.8)).toEqual({ from: 0, to: 1, steps: 5 })
  })
})

describe('sweep body', () => {
  it('builds a request from a row and counts the runs, baseline included', () => {
    const row = makeSweepRow(cat, 'capacity', 1)
    expect(row.valuesText).toBe('0, 200, 400, 600, 800')
    const out = buildSweepBody([row])
    expect(out.errors).toEqual([])
    expect(out.runs).toBe(6)
    expect(out.body).toEqual({ parameters: [{ kind: 'capacity', target_id: 1, values: [0, 200, 400, 600, 800] }] })
  })

  it('fills values from from/to/steps', () => {
    const row = fillValues({ ...makeSweepRow(cat, 'capacity', 1), from: '100', to: '300', steps: '3' })
    expect(row.valuesText).toBe('100, 200, 300')
    const unchanged = fillValues({ ...row, from: 'x' })
    expect(unchanged.valuesText).toBe('100, 200, 300')
  })

  it('explains what is wrong', () => {
    const base = makeSweepRow(cat, 'capacity', 1)
    expect(buildSweepBody([]).errors).toEqual(['Add at least one parameter.'])
    expect(buildSweepBody([{ ...base, targetId: null }]).errors[0]).toMatch(/choose what to vary/)
    expect(buildSweepBody([{ ...base, valuesText: '5' }]).errors[0]).toMatch(/at least 2 different values/)
    expect(buildSweepBody([{ ...base, valuesText: '5, 5, 5' }]).errors[0]).toMatch(/at least 2/)
    expect(buildSweepBody([{ ...base, valuesText: '5, nope' }]).errors[0]).toMatch(/not a number/)
    expect(buildSweepBody([{ ...base, valuesText: '-5, 10' }]).errors[0]).toMatch(/outside/)
    expect(buildSweepBody([base, base]).errors[0]).toMatch(/listed twice/)
    const many = Array.from({ length: 26 }, (_, i) => i).join(',')
    expect(buildSweepBody([{ ...base, valuesText: many }]).errors[0]).toMatch(/at most 25/)
  })

  it('refuses sweeps above 100 runs', () => {
    const vals = Array.from({ length: 25 }, (_, i) => i * 10).join(', ')
    const rows = [
      { ...makeSweepRow(cat, 'capacity', 1), valuesText: vals },
      { ...makeSweepRow(cat, 'capacity', 2), valuesText: vals },
      { ...makeSweepRow(cat, 'strength', 7), valuesText: Array.from({ length: 25 }, (_, i) => i / 25).join(', ') },
      { ...makeSweepRow(cat, 'event_pct', 5), valuesText: Array.from({ length: 25 }, (_, i) => i + 1).join(', ') },
    ]
    expect(sweepRuns(rows)).toBe(101)
    const out = buildSweepBody(rows)
    expect(out.body).toBeNull()
    expect(out.errors).toContain('This needs 101 runs; the limit is 100.')
  })
})

describe('Monte Carlo body', () => {
  it('builds triangular and uniform distributions', () => {
    const row = makeMcRow(cat, 'capacity', 1)
    expect(row).toMatchObject({ type: 'triangular', low: '0', mode: '400', high: '800' })
    const tri = buildMcBody('42', '200', [row])
    expect(tri.errors).toEqual([])
    expect(tri.body).toEqual({ seed: 42, runs: 200, parameters: [
      { kind: 'capacity', target_id: 1, distribution: { type: 'triangular', low: 0, high: 800, mode: 400 } }] })
    const uni = buildMcBody('1', '10', [{ ...row, type: 'uniform' }])
    expect(uni.body?.parameters[0].distribution).toEqual({ type: 'uniform', low: 0, high: 800 })
  })

  it('puts the mode in the middle when the current value is outside the range', () => {
    expect(makeMcRow(cat, 'event_duration', 3).mode).toBe('12.5')      // whole-run event: range 1..24
  })

  it('checks seed, runs and distributions', () => {
    const row = makeMcRow(cat, 'capacity', 1)
    expect(buildMcBody('-1', '200', [row]).errors[0]).toMatch(/seed/)
    expect(buildMcBody('1.5', '200', [row]).errors[0]).toMatch(/seed/)
    expect(buildMcBody('1', '9', [row]).errors[0]).toMatch(/runs/)
    expect(buildMcBody('1', '501', [row]).errors[0]).toMatch(/runs/)
    expect(buildMcBody('1', '20', [{ ...row, low: '10', high: '5' }]).errors[0]).toMatch(/low must be below high/)
    expect(buildMcBody('1', '20', [{ ...row, mode: '900' }]).errors[0]).toMatch(/mode must lie/)
    expect(buildMcBody('1', '20', [{ ...row, low: '' }]).errors[0]).toMatch(/must be numbers/)
    expect(buildMcBody('1', '20', [{ ...row, low: '-5' }]).errors[0]).toMatch(/outside/)
    expect(buildMcBody('1', '20', [row, row]).errors[0]).toMatch(/listed twice/)
    expect(buildMcBody('1', '20', []).errors[0]).toMatch(/at least one/)
  })
})

const metrics = (score: number, over: Partial<RunMetrics> = {}): RunMetrics => ({
  impact_score: score, affected_nodes: 3, failed_nodes: 1, degraded_nodes: 2, impact_hours: 1.5, recovered_at: null,
  peak_time: 0, unserved: { 'electricity (kW)': 40 }, baseline_unserved: { 'electricity (kW)': 0 }, ...over,
})

describe('chart helpers', () => {
  const param: SweepParamResult = {
    kind: 'capacity', target_id: 1, label: 'Capacity of Generator', unit: 'kW', baseline_value: 400,
    points: [
      { value: 0, metrics: metrics(0.8, { recovered_at: 6 }), node_levels: {} },
      { value: 400, metrics: metrics(0.2), node_levels: {} },
    ],
    summary: { score_min: 0.2, score_max: 0.8, score_range: 0.6, affected_range: 0, trend: 'decreasing', largest_step: null },
  }

  it('reads any metric from a run', () => {
    const m = metrics(0.5, { recovered_at: 8 })
    expect(metricValue(m, 'impact_score')).toBe(0.5)
    expect(metricValue(m, 'failed_nodes')).toBe(1)
    expect(metricValue(m, 'recovered_at')).toBe(8)
    expect(metricValue(metrics(0.5), 'recovered_at')).toBeNull()
    expect(metricValue(m, 'unserved:electricity (kW)')).toBe(40)
    expect(metricValue(m, 'unserved:water (kL/day)')).toBe(0)
  })

  it('builds series, keeping gaps as null', () => {
    expect(chartSeries(param, 'impact_score')).toEqual([{ x: 0, y: 0.8 }, { x: 400, y: 0.2 }])
    expect(chartSeries(param, 'recovered_at')).toEqual([{ x: 0, y: 6 }, { x: 400, y: null }])
    expect(unservedKeys(param)).toEqual(['electricity (kW)'])
  })

  it('offers a metric list and a sensible default per kind', () => {
    expect(metricOptions(['electricity (kW)']).map((o) => o.key)).toEqual([
      'impact_score', 'affected_nodes', 'failed_nodes', 'degraded_nodes', 'impact_hours', 'recovered_at', 'unserved:electricity (kW)'])
    expect(defaultMetric('event_duration')).toBe('impact_hours')
    expect(defaultMetric('capacity')).toBe('impact_score')
  })

  it('labels histogram bins', () => {
    expect(histogramRows({ edges: [0, 0.5, 1], counts: [3, 7] })).toEqual([
      { label: '0–0.5', count: 3 }, { label: '0.5–1', count: 7 }])
    expect(histogramRows({ edges: [0.455, 0.455], counts: [20] })).toEqual([{ label: '0.455', count: 20 }])
  })
})

describe('levelChanges', () => {
  const nodes = [
    { id: 1, name: 'B', category: 'building' as const }, { id: 2, name: 'A', category: 'building' as const },
    { id: 3, name: 'C', category: 'road' as const },
  ]
  it('lists only nodes whose level changed, worst first', () => {
    const rows = levelChanges({ '1': 0.4, '2': 0.9, '3': 1 }, { '1': 1, '2': 1, '3': 1 }, nodes)
    expect(rows.map((r) => [r.name, +r.delta.toFixed(2)])).toEqual([['B', -0.6], ['A', -0.1]])
  })
  it('breaks ties by name and ignores tiny differences', () => {
    const rows = levelChanges({ '1': 0.5, '2': 0.5, '3': 0.99999 }, { '1': 1, '2': 1, '3': 1 }, nodes)
    expect(rows.map((r) => r.name)).toEqual(['A', 'B'])
  })
})
