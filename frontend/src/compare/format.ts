import type { Comparison } from '../types'

export const SERIES_COLORS = ['#EBA574', '#B8A4F5', '#F2B63D', '#4ADE80', '#F472B6', '#A8A29E']
export const seriesColor = (i: number) => SERIES_COLORS[i % SERIES_COLORS.length]

/** Lighter versions of the same hues, for TEXT on dark backgrounds (the strong colours are fine for fills and borders). */
const SERIES_TEXT = ['#EBA574', '#D5C9FB', '#F7CF76', '#86EFAC', '#F9A8D4', '#D6CEC3']
export const seriesTextColor = (i: number) => SERIES_TEXT[i % SERIES_TEXT.length]

/** Formats one metric cell. Rows differ in precision; a missing recovery time means "not restored". */
export function fmtMetric(key: string, v: number | null): string {
  if (v === null) return key === 'recovered_at' ? 'not restored' : '—'
  if (key === 'impact_score' || key === 'adjusted_score') return v.toFixed(3)
  if (key === 'weighted_loss' || key === 'impact_hours') return v.toFixed(2)
  return String(v)
}

/** "#12 v2": a short axis label for charts. */
export const shortLabel = (c: Comparison, i: number) => `#${c.simulations[i].id} v${c.simulations[i].scenario_version}`

export function chartRows(c: Comparison) {
  const get = (key: string) => c.metrics.find((m) => m.key === key)?.values ?? []
  const raw = get('impact_score'), adj = get('adjusted_score'), failed = get('failed_nodes'), degraded = get('degraded_nodes')
  return c.simulations.map((_, i) => ({
    name: shortLabel(c, i), raw: raw[i] ?? 0, adjusted: adj[i] ?? 0, failed: failed[i] ?? 0, degraded: degraded[i] ?? 0,
  }))
}

export const fmtLevel = (x: number | null) => (x === null ? '—' : `${Math.round(x * 100)}%`)

/** Colour for a node's level relative to the reference run. */
export function deltaTone(delta: number): string {
  if (delta > 1e-6) return 'text-ok'
  if (delta < -1e-6) return 'text-red-400'
  return 'text-slate-300'
}