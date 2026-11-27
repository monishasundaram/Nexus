import type {
  Analysis, Distribution, MonteCarloBody, ParamCatalog, ParamKind, RunMetrics, SweepBody, SweepParamResult, Trend,
} from '../types'

export const MAX_PARAMS = 5
export const MAX_VALUES = 25
export const MAX_SWEEP_RUNS = 100
export const MIN_MC_RUNS = 10
export const MAX_MC_RUNS = 500
export const MAX_SEED = 2_147_483_647

export const KIND_ORDER: ParamKind[] = ['capacity', 'demand_pct', 'strength', 'event_duration', 'event_pct']
export const KIND_LABEL: Record<ParamKind, string> = {
  capacity: 'Node capacity',
  demand_pct: 'Node demand (% of nominal)',
  strength: 'Dependency strength',
  event_duration: 'Event duration (hours)',
  event_pct: 'Event percentage',
}

const round6 = (x: number) => Math.round(x * 1e6) / 1e6

/** Three decimals, no trailing zeros. */
export const num3 = (x: number) => String(+x.toFixed(3))

/** `steps` evenly spaced numbers from `from` to `to`, both included. */
export function linspace(from: number, to: number, steps: number): number[] {
  const n = Math.floor(steps)
  if (!Number.isFinite(from) || !Number.isFinite(to) || !Number.isFinite(n) || n < 1) return []
  if (n === 1) return [round6(from)]
  return Array.from({ length: n }, (_, i) => round6(from + ((to - from) * i) / (n - 1)))
}

/** "0, 200 400; 600" -> [0, 200, 400, 600]. Duplicates are dropped; anything that is not a number is an error. */
export function parseValues(text: string): { values: number[]; error: string | null } {
  const values: number[] = []
  for (const token of text.split(/[,;\s]+/).filter((t) => t !== '')) {
    const v = Number(token)
    if (!Number.isFinite(v)) return { values: [], error: `“${token}” is not a number` }
    if (!values.includes(v)) values.push(v)
  }
  return { values, error: null }
}

/** Mirrors the server's rules, so mistakes show up before the request is sent. The server still checks everything. */
export function checkValue(kind: ParamKind, v: number): string | null {
  if (!Number.isFinite(v)) return 'values must be numbers'
  if (kind === 'capacity' && (v < 0 || v > 1e9)) return `capacity ${v} is outside 0 to 1,000,000,000`
  if (kind === 'demand_pct' && (v < 0 || v > 1000)) return `demand ${v}% is outside 0 to 1000`
  if (kind === 'strength' && (v < 0 || v > 1)) return `strength ${v} is outside 0 to 1`
  if (kind === 'event_duration' && v <= 0) return `duration ${v} h must be above 0`
  if (kind === 'event_pct' && (v <= 0 || v > 100)) return `percentage ${v} must be above 0 and at most 100`
  return null
}

// ---------- targets ----------
export interface TargetOption { id: number; label: string; current: string }

export function targetOptions(kind: ParamKind, cat: ParamCatalog): TargetOption[] {
  switch (kind) {
    case 'capacity':
      return cat.nodes.map((n) => ({ id: n.id, label: n.name, current: `${num3(n.capacity)}${n.unit ? ` ${n.unit}` : ''}` }))
    case 'demand_pct':
      return cat.nodes.filter((n) => n.has_demand).map((n) => ({ id: n.id, label: n.name, current: '100% (declared demand)' }))
    case 'strength':
      return cat.edges.map((e) => ({ id: e.id, label: `${e.label} (${e.relationship_type})`, current: num3(e.strength) }))
    case 'event_duration':
      return cat.events.filter((e) => e.can_vary_duration).map((e) => ({
        id: e.id, label: e.label, current: e.duration === null ? 'the whole run' : `${num3(e.duration)} h`,
      }))
    case 'event_pct':
      return cat.events.filter((e) => e.can_vary_pct).map((e) => ({
        id: e.id, label: e.label, current: e.pct === null ? '—' : `${num3(e.pct)}%`,
      }))
  }
}

/** The number the scenario uses today (null = not a number, e.g. an event that lasts the whole run). */
export function baselineOf(kind: ParamKind, id: number | null, cat: ParamCatalog): number | null {
  if (id === null) return null
  if (kind === 'capacity') return cat.nodes.find((n) => n.id === id)?.capacity ?? null
  if (kind === 'demand_pct') return 100
  if (kind === 'strength') return cat.edges.find((e) => e.id === id)?.strength ?? null
  if (kind === 'event_duration') return cat.events.find((e) => e.id === id)?.duration ?? null
  return cat.events.find((e) => e.id === id)?.pct ?? null
}

/** A sensible first range around the current value. The user can change everything. */
export function suggestRange(kind: ParamKind, baseline: number | null): { from: number; to: number; steps: number } {
  switch (kind) {
    case 'capacity':
      return { from: 0, to: baseline && baseline > 0 ? round6(baseline * 2) : 100, steps: 5 }
    case 'demand_pct':
      return { from: 50, to: 150, steps: 5 }
    case 'strength':
      return { from: 0, to: 1, steps: 5 }
    case 'event_duration':
      return baseline && baseline > 0
        ? { from: round6(baseline / 2), to: round6(baseline * 2), steps: 5 }
        : { from: 1, to: 24, steps: 5 }
    case 'event_pct':
      return { from: 20, to: 100, steps: 5 }
  }
}

// ---------- sweep drafts ----------
export interface SweepDraft {
  kind: ParamKind
  targetId: number | null
  from: string
  to: string
  steps: string
  valuesText: string
}

export function makeSweepRow(cat: ParamCatalog, kind: ParamKind, targetId?: number): SweepDraft {
  const id = targetId ?? targetOptions(kind, cat)[0]?.id ?? null
  const r = suggestRange(kind, baselineOf(kind, id, cat))
  return { kind, targetId: id, from: String(r.from), to: String(r.to), steps: String(r.steps),
    valuesText: linspace(r.from, r.to, r.steps).join(', ') }
}

export function fillValues(row: SweepDraft): SweepDraft {
  const vals = linspace(Number(row.from), Number(row.to), Number(row.steps))
  return vals.length ? { ...row, valuesText: vals.join(', ') } : row
}

export function sweepRuns(rows: SweepDraft[]): number {
  return 1 + rows.reduce((sum, r) => sum + parseValues(r.valuesText).values.length, 0)
}

export function buildSweepBody(rows: SweepDraft[]): { body: SweepBody | null; errors: string[]; runs: number } {
  const errors: string[] = []
  const parameters: SweepBody['parameters'] = []
  const seen = new Set<string>()
  if (rows.length === 0) errors.push('Add at least one parameter.')
  if (rows.length > MAX_PARAMS) errors.push(`Use at most ${MAX_PARAMS} parameters.`)
  rows.forEach((r, i) => {
    const who = `Parameter ${i + 1}`
    if (r.targetId === null) return void errors.push(`${who}: choose what to vary.`)
    const key = `${r.kind}:${r.targetId}`
    if (seen.has(key)) return void errors.push(`${who}: the same parameter is listed twice.`)
    seen.add(key)
    const { values, error } = parseValues(r.valuesText)
    if (error) return void errors.push(`${who}: ${error}.`)
    if (values.length < 2) return void errors.push(`${who}: give at least 2 different values.`)
    if (values.length > MAX_VALUES) return void errors.push(`${who}: at most ${MAX_VALUES} values.`)
    const bad = values.map((v) => checkValue(r.kind, v)).find((m) => m !== null)
    if (bad) return void errors.push(`${who}: ${bad}.`)
    parameters.push({ kind: r.kind, target_id: r.targetId, values })
  })
  const runs = sweepRuns(rows)
  if (runs > MAX_SWEEP_RUNS) errors.push(`This needs ${runs} runs; the limit is ${MAX_SWEEP_RUNS}.`)
  return { body: errors.length ? null : { parameters }, errors, runs }
}

// ---------- Monte Carlo drafts ----------
export interface McDraft {
  kind: ParamKind
  targetId: number | null
  type: 'uniform' | 'triangular'
  low: string
  mode: string
  high: string
}

export function makeMcRow(cat: ParamCatalog, kind: ParamKind, targetId?: number): McDraft {
  const id = targetId ?? targetOptions(kind, cat)[0]?.id ?? null
  const base = baselineOf(kind, id, cat)
  const r = suggestRange(kind, base)
  const mode = base !== null && base >= r.from && base <= r.to ? base : round6((r.from + r.to) / 2)
  return { kind, targetId: id, type: 'triangular', low: String(r.from), mode: String(mode), high: String(r.to) }
}

const isInt = (s: string) => s.trim() !== '' && Number.isInteger(Number(s))

export function buildMcBody(seed: string, runs: string, rows: McDraft[]): { body: MonteCarloBody | null; errors: string[] } {
  const errors: string[] = []
  const parameters: MonteCarloBody['parameters'] = []
  const seen = new Set<string>()
  if (!isInt(seed) || Number(seed) < 0 || Number(seed) > MAX_SEED) errors.push(`The seed must be a whole number from 0 to ${MAX_SEED}.`)
  if (!isInt(runs) || Number(runs) < MIN_MC_RUNS || Number(runs) > MAX_MC_RUNS)
    errors.push(`The number of runs must be a whole number from ${MIN_MC_RUNS} to ${MAX_MC_RUNS}.`)
  if (rows.length === 0) errors.push('Add at least one parameter.')
  if (rows.length > MAX_PARAMS) errors.push(`Use at most ${MAX_PARAMS} parameters.`)
  rows.forEach((r, i) => {
    const who = `Parameter ${i + 1}`
    if (r.targetId === null) return void errors.push(`${who}: choose what to vary.`)
    const key = `${r.kind}:${r.targetId}`
    if (seen.has(key)) return void errors.push(`${who}: the same parameter is listed twice.`)
    seen.add(key)
    const low = r.low.trim() === '' ? NaN : Number(r.low)
    const high = r.high.trim() === '' ? NaN : Number(r.high)
    const mode = r.mode.trim() === '' ? NaN : Number(r.mode)
    if (!Number.isFinite(low) || !Number.isFinite(high)) return void errors.push(`${who}: low and high must be numbers.`)
    if (!(low < high)) return void errors.push(`${who}: low must be below high.`)
    const dist: Distribution = { type: r.type, low, high }
    if (r.type === 'triangular') {
      if (!Number.isFinite(mode)) return void errors.push(`${who}: the most likely value (mode) must be a number.`)
      if (mode < low || mode > high) return void errors.push(`${who}: the mode must lie between low and high.`)
      dist.mode = mode
    }
    const bad = [low, high, ...(r.type === 'triangular' ? [mode] : [])].map((v) => checkValue(r.kind, v)).find((m) => m !== null)
    if (bad) return void errors.push(`${who}: ${bad}.`)
    parameters.push({ kind: r.kind, target_id: r.targetId, distribution: dist })
  })
  return { body: errors.length ? null : { seed: Number(seed), runs: Number(runs), parameters }, errors }
}

// ---------- charts and tables ----------
export interface MetricOption { key: string; label: string }

export function metricOptions(unservedKeys: string[]): MetricOption[] {
  return [
    { key: 'impact_score', label: 'Impact score (index)' },
    { key: 'affected_nodes', label: 'Affected nodes' },
    { key: 'failed_nodes', label: 'Failed nodes' },
    { key: 'degraded_nodes', label: 'Degraded nodes' },
    { key: 'impact_hours', label: 'Impact-hours' },
    { key: 'recovered_at', label: 'Recovery time (h)' },
    ...unservedKeys.map((k) => ({ key: `unserved:${k}`, label: `Unserved ${k}` })),
  ]
}

/** Duration does not change the peak score, so impact-hours is the informative default for it. */
export function defaultMetric(kind: ParamKind): string {
  return kind === 'event_duration' ? 'impact_hours' : 'impact_score'
}

export function metricValue(m: RunMetrics, key: string): number | null {
  if (key.startsWith('unserved:')) return m.unserved[key.slice('unserved:'.length)] ?? 0
  if (key === 'recovered_at') return m.recovered_at
  const v = (m as unknown as Record<string, unknown>)[key]
  return typeof v === 'number' ? v : null
}

export function chartSeries(p: SweepParamResult, metric: string): { x: number; y: number | null }[] {
  return p.points.map((pt) => ({ x: pt.value, y: metricValue(pt.metrics, metric) }))
}

export function unservedKeys(p: SweepParamResult): string[] {
  return [...new Set(p.points.flatMap((pt) => Object.keys(pt.metrics.unserved)))].sort()
}

export function histogramRows(h: { edges: number[]; counts: number[] }): { label: string; count: number }[] {
  if (h.counts.length === 1) {
    const [lo, hi] = h.edges
    return [{ label: lo === hi ? num3(lo) : `${num3(lo)}–${num3(hi)}`, count: h.counts[0] }]
  }
  return h.counts.map((count, i) => ({ label: `${num3(h.edges[i])}–${num3(h.edges[i + 1])}`, count }))
}

export interface LevelChange { id: number; name: string; before: number; after: number; delta: number }

/** Nodes whose service level at a tested value differs from the current scenario's level. */
export function levelChanges(
  levels: Record<string, number>, current: Record<string, number>, nodes: Analysis['nodes'],
): LevelChange[] {
  return nodes
    .map((n) => ({ id: n.id, name: n.name, before: current[String(n.id)] ?? 0, after: levels[String(n.id)] ?? 0 }))
    .map((r) => ({ ...r, delta: r.after - r.before }))
    .filter((r) => Math.abs(r.delta) > 5e-4)
    .sort((a, b) => a.delta - b.delta || a.name.localeCompare(b.name))
}

export const TREND_TEXT: Record<Trend, string> = {
  flat: 'no change in the impact score',
  increasing: 'impact score rises as the value rises',
  decreasing: 'impact score falls as the value rises',
  'non-monotone': 'impact score does not move in one direction',
}

export function signed(x: number): string {
  const s = num3(x)
  return x > 0 ? `+${s}` : s
}
