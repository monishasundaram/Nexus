import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, del, formatDate, post } from '../api/client'
import { btn, btnDanger, btnPrimary, inputClass } from '../components/formStyles'
import { score } from '../results/format'
import type { Comparison, ComparisonSummary, SimulationRow } from '../types'

const MAX = 6

export default function Compare() {
  const nav = useNavigate()
  const [rows, setRows] = useState<SimulationRow[] | null>(null)
  const [recent, setRecent] = useState<ComparisonSummary[]>([])
  const [picked, setPicked] = useState<number[]>([])
  const [q, setQ] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [tick, setTick] = useState(0)

  useEffect(() => {
    let cancelled = false
    Promise.all([api<SimulationRow[]>('/simulations?limit=200'), api<ComparisonSummary[]>('/comparisons')])
      .then(([r, c]) => { if (!cancelled) { setRows(r.filter((x) => x.status === 'completed' && x.metrics)); setRecent(c) } })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [tick])

  const byId = useMemo(() => new Map((rows ?? []).map((r) => [r.id, r])), [rows])
  const envs = new Set(picked.map((id) => byId.get(id)?.environment_id))
  const mixed = envs.size > 1
  const term = q.trim().toLowerCase()
  const shown = (rows ?? []).filter((r) => !term || r.scenario_name.toLowerCase().includes(term) || r.environment_name.toLowerCase().includes(term))

  function toggle(id: number) {
    setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length < MAX ? [...p, id] : p))
  }

  async function go() {
    setBusy(true)
    setError(null)
    try {
      const c = await post<Comparison>('/comparisons', { simulation_ids: picked })
      nav(`/compare/${c.id}`)
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }

  async function remove(id: number) {
    try {
      await del(`/comparisons/${id}`)
      setTick((t) => t + 1)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">Scenario Comparison</h1>
      <p className="max-w-3xl text-sm text-slate-400">
        Pick two to {MAX} saved simulations of the <b>same environment</b>. The first one you pick is the <b>reference</b>; the others are compared to it.
        To compare an intervention against its baseline, use the <Link to="/interventions" className="text-accent underline">Intervention Planner</Link>.
      </p>

      {error && <div className="rounded-xl border border-danger/40 bg-danger/10 p-3 text-sm text-red-400">{error}</div>}
      {!rows && !error && <p className="text-slate-400">Loading…</p>}
      {rows && rows.length === 0 && (
        <div className="rounded-xl border border-dashed border-white/20 bg-card p-8 text-center">
          <p className="font-medium">No simulations to compare yet</p>
          <p className="mt-1 text-sm text-slate-400">Run at least two in <Link to="/scenarios" className="text-accent underline">Scenarios</Link>.</p>
        </div>
      )}

      {rows && rows.length > 0 && (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <div className="w-64"><input className={inputClass} placeholder="Search by scenario or environment" value={q} onChange={(e) => setQ(e.target.value)} /></div>
            <button className={btnPrimary} disabled={busy || picked.length < 2 || mixed} onClick={go}>Compare {picked.length || ''} selected</button>
            {picked.length > 0 && <button className={btn} onClick={() => setPicked([])}>Clear</button>}
            {mixed && <span className="text-xs text-red-400">The selection mixes environments. Pick simulations of one environment.</span>}
          </div>
          <div className="overflow-x-auto rounded-xl border border-white/10" tabIndex={0} role="region" aria-label="Scrollable table">
            <table className="w-full min-w-190 text-left text-sm">
              <thead className="bg-surface text-xs uppercase tracking-wide text-slate-400">
                <tr><th className="px-3 py-2" /><th className="px-3 py-2">#</th><th className="px-3 py-2">Scenario</th><th className="px-3 py-2">Environment</th><th className="px-3 py-2">Run</th><th className="px-3 py-2 text-right">Score</th><th className="px-3 py-2 text-right">Affected</th></tr>
              </thead>
              <tbody>
                {shown.map((r) => {
                  const idx = picked.indexOf(r.id)
                  return (
                    <tr key={r.id} className={`cursor-pointer border-t border-white/5 hover:bg-white/5 ${idx >= 0 ? 'bg-accent/10' : ''}`} onClick={() => toggle(r.id)}>
                      <td className="px-3 py-1.5"><input type="checkbox" readOnly checked={idx >= 0} aria-label={`Select simulation ${r.id}`} /></td>
                      <td className="px-3 py-1.5 text-slate-400">{r.id}</td>
                      <td className="px-3 py-1.5 font-medium">{r.scenario_name} <span className="text-xs text-slate-400">v{r.scenario_version}</span>
                        {idx === 0 && <span className="ml-2 rounded bg-accent/20 px-1.5 text-xs text-accent">reference</span>}
                        {idx > 0 && <span className="ml-2 rounded bg-white/10 px-1.5 text-xs">#{idx + 1}</span>}</td>
                      <td className="px-3 py-1.5 text-slate-400">{r.environment_name}</td>
                      <td className="px-3 py-1.5 text-xs text-slate-400">{formatDate(r.started_at)}</td>
                      <td className="px-3 py-1.5 text-right">{r.metrics ? score(r.metrics.impact_score) : '—'}</td>
                      <td className="px-3 py-1.5 text-right">{r.metrics ? `${r.metrics.affected_nodes} / ${r.node_count}` : '—'}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      )}

      <section className="space-y-2">
        <h2 className="font-medium">Recent comparisons</h2>
        {recent.length === 0 && <p className="text-sm text-slate-400">None yet.</p>}
        <ul className="space-y-1">
          {recent.map((c) => (
            <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-white/10 bg-card px-3 py-2 text-sm">
              <span>
                {c.available ? <Link to={`/compare/${c.id}`} className="text-accent hover:underline">{c.labels.join('  vs  ')}</Link>
                  : <span className="text-slate-400">{c.labels.join('  vs  ')} (unavailable)</span>}
                <span className="ml-2 text-xs text-slate-400">{formatDate(c.created_at)}</span>
              </span>
              <button className={btnDanger} onClick={() => remove(c.id)}>Remove</button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}