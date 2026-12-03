import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, formatDate } from '../api/client'
import DiffGraph from '../components/DiffGraph'
import { inputClass } from '../components/formStyles'
import { chartRows, deltaTone, fmtLevel, fmtMetric, seriesColor, seriesTextColor, shortLabel } from '../compare/format'
import { amount } from '../results/format'
import type { Category, Comparison, Snapshot } from '../types'

const TONE = { warning: 'border-warn/50 bg-warn/10 text-amber-200', info: 'border-white/15 bg-white/5 text-slate-300' } as const

export default function ComparisonView() {
  const { cid } = useParams()
  return <Loader key={cid} id={Number(cid)} />
}

function Loader({ id }: { id: number }) {
  const [data, setData] = useState<Comparison | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    let cancelled = false
    api<Comparison>(`/comparisons/${id}`)
      .then((c) => { if (!cancelled) setData(c) })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [id])
  if (error)
    return (
      <div className="rounded-xl border border-danger/40 bg-danger/10 p-4 text-red-400">
        {error} <Link to="/compare" className="underline">Back to comparisons</Link>
      </div>
    )
  if (!data) return <div className="text-slate-400">Loading…</div>
  return <View c={data} />
}

function View({ c }: { c: Comparison }) {
  const n = c.simulations.length
  const [graphIdx, setGraphIdx] = useState(1)
  const [snap, setSnap] = useState<Snapshot | null>(null)
  const [snapError, setSnapError] = useState<string | null>(null)
  const [changedOnly, setChangedOnly] = useState(true)
  const [dim, setDim] = useState(true)
  const [query, setQuery] = useState('')

  useEffect(() => {
    let cancelled = false
    api<Snapshot>(`/simulations/${c.simulations[graphIdx].id}/snapshot`)
      .then((s) => { if (!cancelled) { setSnap(s); setSnapError(null) } })
      .catch((e: Error) => { if (!cancelled) setSnapError(e.message) })
    return () => { cancelled = true }
  }, [c, graphIdx])

  const rows = useMemo(() => c.nodes.filter((r) => (!changedOnly || r.spread > 1e-6 || !r.in_all)
    && (!query.trim() || r.name.toLowerCase().includes(query.trim().toLowerCase()))), [c, changedOnly, query])
  const data = useMemo(() => chartRows(c), [c])
  const refLabel = c.simulations[0].label
  const category = (x: Category) => x

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link to="/compare" className="text-sm text-slate-400 hover:text-accent">← Comparisons</Link>
        <h1 className="text-xl font-semibold">Comparison #{c.id}</h1>
        <span className="text-xs text-slate-400">{c.simulations[0].environment_name} · model v{c.simulations[0].model_version} · {formatDate(c.created_at)}</span>
      </div>

      {c.warnings.length > 0 && (
        <section className="space-y-1.5">
          <h2 className="text-sm font-medium">Reliability notes ({c.warnings.length})</h2>
          {c.warnings.map((w, i) => (
            <div key={i} className={`rounded-md border px-3 py-2 text-xs ${TONE[w.level]}`}><span className="font-medium uppercase">{w.level}</span> · {w.message}</div>
          ))}
        </section>
      )}

      <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {c.simulations.map((s, i) => (
          <div key={s.id} className="space-y-1.5 rounded-xl border bg-card p-3 text-sm" style={{ borderColor: seriesColor(i) }}>
            <div className="flex items-start justify-between gap-2">
              <Link to={`/results/${s.id}`} className="font-medium hover:text-accent">{s.scenario_name} <span className="text-xs text-slate-400">v{s.scenario_version} · #{s.id}</span></Link>
              {i === 0 && <span className="shrink-0 rounded bg-accent/20 px-1.5 text-xs text-accent">reference</span>}
            </div>
            <div>
              <h3 className="text-xs uppercase tracking-wide text-slate-400">Events</h3>
              <ul className="list-disc space-y-0.5 pl-4 text-xs text-slate-300">{s.events.map((e, k) => <li key={k}>{e}</li>)}</ul>
            </div>
            <div>
              <h3 className="text-xs uppercase tracking-wide text-slate-400">Interventions</h3>
              {s.modifications.length === 0 ? <p className="text-xs text-slate-400">None</p>
                : <ul className="list-disc space-y-0.5 pl-4 text-xs text-slate-300">{s.modifications.map((m, k) => <li key={k}>{m}</li>)}</ul>}
            </div>
          </div>
        ))}
      </section>

      <section className="grid gap-3 lg:grid-cols-2">
        <div className="rounded-xl border border-white/10 bg-card p-3">
          <h2 className="mb-2 text-sm font-medium">Impact score: raw vs adjusted</h2>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={data} margin={{ top: 8, right: 8, bottom: 8, left: 0 }}>
                <CartesianGrid stroke="#2F383F" strokeDasharray="3 3" />
                <XAxis dataKey="name" stroke="#94A3B8" /><YAxis domain={[0, 1]} stroke="#94A3B8" />
                <Tooltip contentStyle={{ background: '#14181B', border: '1px solid #2F383F' }} />
                <Legend formatter={(value: string) => <span style={{ color: '#CBD5E1' }}>{value}</span>} />
                <Bar dataKey="raw" name="Raw (own baseline)" fill="#FFC107" isAnimationActive={false} />
                <Bar dataKey="adjusted" name="Adjusted (shared nodes)" fill="#7FA6C9" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="rounded-xl border border-white/10 bg-card p-3">
          <h2 className="mb-2 text-sm font-medium">Failed and degraded nodes</h2>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={data} margin={{ top: 8, right: 8, bottom: 8, left: 0 }}>
                <CartesianGrid stroke="#2F383F" strokeDasharray="3 3" />
                <XAxis dataKey="name" stroke="#94A3B8" /><YAxis allowDecimals={false} stroke="#94A3B8" />
                <Tooltip contentStyle={{ background: '#14181B', border: '1px solid #2F383F' }} />
                <Legend formatter={(value: string) => <span style={{ color: '#CBD5E1' }}>{value}</span>} />
                <Bar dataKey="failed" name="Failed" stackId="a" fill="#EF4444" isAnimationActive={false} />
                <Bar dataKey="degraded" name="Degraded" stackId="a" fill="#FB923C" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      <section className="space-y-2">
        <h2 className="text-sm font-medium">Metrics</h2>
        <div className="overflow-x-auto rounded-xl border border-white/10" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-150 text-left text-sm">
            <thead className="bg-surface text-xs uppercase tracking-wide text-slate-400">
              <tr><th className="px-3 py-2">Metric</th>{c.simulations.map((_, i) => <th key={i} className="px-3 py-2 text-right" style={{ color: seriesTextColor(i) }}>{shortLabel(c, i)}</th>)}</tr>
            </thead>
            <tbody>
              {c.metrics.map((m) => (
                <tr key={m.key} className="border-t border-white/5">
                  <td className="px-3 py-1.5">{m.label}</td>
                  {m.values.map((v, i) => <td key={i} className={`px-3 py-1.5 text-right ${m.best.includes(i) ? 'font-semibold text-ok' : ''}`}>{fmtMetric(m.key, v)}</td>)}
                </tr>
              ))}
              {c.unserved.map((u) => (
                <tr key={u.key} className="border-t border-white/5">
                  <td className="px-3 py-1.5">Unserved {u.key} (baseline → scenario)</td>
                  {u.scenario.map((v, i) => <td key={i} className="px-3 py-1.5 text-right">{u.baseline[i] === null ? '—' : `${amount(u.baseline[i] as number)} → ${v === null ? '—' : amount(v)}`}</td>)}
                </tr>
              ))}
              {c.categories.map((k) => (
                <tr key={k.category} className="border-t border-white/5">
                  <td className="px-3 py-1.5 capitalize">Score: {category(k.category as Category)} nodes</td>
                  {k.values.map((v, i) => <td key={i} className="px-3 py-1.5 text-right">{v === null ? '—' : v.toFixed(3)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-400">Green marks the lowest value in a row, where lower is better. {c.notes[0]}</p>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-medium">Why do the results differ?</h2>
        {c.explanations.map((e) => (
          <div key={e.simulation_id} className="space-y-1.5 rounded-xl border border-white/10 bg-card p-3 text-sm">
            <p className="font-medium">{e.headline}</p>
            <ul className="list-disc space-y-1 pl-5 text-xs text-slate-300">{e.details.map((d, i) => <li key={i}>{d}</li>)}</ul>
          </div>
        ))}
        <p className="text-xs text-slate-400">{c.notes[1]} These explanations are generated from the stored results by fixed rules; nothing is estimated.</p>
      </section>

      <section className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-sm font-medium">Where the service levels differ</h2>
          <label className="flex items-center gap-2 text-xs text-slate-400">
            Graph of
            <select className={`${inputClass} w-64`} value={graphIdx} onChange={(e) => setGraphIdx(Number(e.target.value))} aria-label="Graph of simulation">
              {c.simulations.map((s, i) => i > 0 && <option key={s.id} value={i}>{s.label}</option>)}
            </select>
            vs {refLabel}
          </label>
          <label className="flex items-center gap-1.5 text-xs text-slate-400"><input type="checkbox" checked={dim} onChange={(e) => setDim(e.target.checked)} />Dim unchanged nodes</label>
          <span className="flex items-center gap-3 text-xs text-slate-400">
            <span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-ok" />more service</span>
            <span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-danger" />less service</span>
            <span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-plasma" />only in this run · steel-blue edges are added connections</span>
          </span>
        </div>
        <div className="overflow-hidden rounded-xl border border-white/10" style={{ height: '60vh', minHeight: 400 }}>
          {snap ? <DiffGraph snapshot={snap} rows={c.nodes} refIdx={0} selIdx={graphIdx} dimUnchanged={dim} />
            : <div className="p-6 text-slate-400">{snapError ?? 'Loading graph…'}</div>}
        </div>
      </section>

      <section className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-sm font-medium">Node-by-node service levels</h2>
          <label className="flex items-center gap-1.5 text-xs text-slate-400"><input type="checkbox" checked={changedOnly} onChange={(e) => setChangedOnly(e.target.checked)} />Changed nodes only</label>
          <div className="w-48"><input className={inputClass} placeholder="Search nodes" value={query} onChange={(e) => setQuery(e.target.value)} /></div>
          <span className="text-xs text-slate-400">{rows.length} of {c.nodes.length} nodes · {c.common_node_count} shared by every run</span>
        </div>
        <div className="overflow-x-auto rounded-xl border border-white/10" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-150 text-left text-sm">
            <thead className="bg-surface text-xs uppercase tracking-wide text-slate-400">
              <tr><th className="px-3 py-2">Node</th><th className="px-3 py-2">Category</th>{c.simulations.map((_, i) => <th key={i} className="px-3 py-2 text-right" style={{ color: seriesTextColor(i) }}>{shortLabel(c, i)}</th>)}</tr>
            </thead>
            <tbody>
              {rows.length === 0 && <tr><td colSpan={2 + n} className="px-3 py-6 text-center text-slate-400">No nodes differ between these runs.</td></tr>}
              {rows.map((r) => (
                <tr key={r.node_id} className="border-t border-white/5">
                  <td className="px-3 py-1.5 font-medium">{r.name}{!r.in_all && <span className="ml-2 rounded bg-plasma/20 px-1.5 text-xs text-sky-300">not in every run</span>}</td>
                  <td className="px-3 py-1.5 capitalize text-slate-400">{r.category}</td>
                  {r.levels.map((l, i) => {
                    const ref = r.levels[0]
                    return <td key={i} className={`px-3 py-1.5 text-right ${i > 0 && l !== null && ref !== null ? deltaTone(l - ref) : ''}`}>{fmtLevel(l)}</td>
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}