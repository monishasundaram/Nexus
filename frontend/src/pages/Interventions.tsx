import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, post } from '../api/client'
import { btn, btnPrimary, inputClass } from '../components/formStyles'
import { score } from '../results/format'
import type { Comparison, Scenario, SimulationDetail, SimulationRow } from '../types'

const keyOf = (s: Scenario) => `${s.environment_id}::${s.name.toLowerCase()}`

export default function Interventions() {
  const nav = useNavigate()
  const [scenarios, setScenarios] = useState<Scenario[] | null>(null)
  const [sims, setSims] = useState<SimulationRow[]>([])
  const [lineage, setLineage] = useState('')
  const [picked, setPicked] = useState<number[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [tick, setTick] = useState(0)

  useEffect(() => {
    let cancelled = false
    Promise.all([api<Scenario[]>('/scenarios'), api<SimulationRow[]>('/simulations?limit=200')])
      .then(([s, r]) => { if (!cancelled) { setScenarios(s); setSims(r.filter((x) => x.status === 'completed')) } })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [tick])

  const lineages = useMemo(() => {
    const m = new Map<string, Scenario[]>()
    for (const s of scenarios ?? []) m.set(keyOf(s), [...(m.get(keyOf(s)) ?? []), s])
    return [...m.entries()].map(([key, list]) => ({ key, list: list.sort((a, b) => a.version - b.version) }))
      .sort((a, b) => a.list[0].name.localeCompare(b.list[0].name))
  }, [scenarios])

  const current = lineages.find((l) => l.key === lineage) ?? lineages[0]
  const latestSim = (scenarioId: number) => sims.find((s) => s.scenario_id === scenarioId) // the list is newest first

  async function guarded(fn: () => Promise<void>) {
    setBusy(true)
    setError(null)
    try {
      await fn()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const newVersion = (s: Scenario) => guarded(async () => {
    const v = await post<Scenario>(`/scenarios/${s.id}/new-version`)
    nav(`/scenarios/${v.id}`)
  })
  const run = (s: Scenario) => guarded(async () => {
    await post<SimulationDetail>(`/scenarios/${s.id}/simulate`)
    setTick((t) => t + 1)
  })
  const toggle = (id: number) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]))

  const chosen = (current?.list ?? []).filter((s) => picked.includes(s.id))

  const compare = () => guarded(async () => {
    const ids: number[] = []
    for (const s of chosen) { // lowest version first, so the baseline is the reference
      let sim = latestSim(s.id)
      if (!sim) {
        if (s.status !== 'final') throw new Error(`Version ${s.version} is a draft with no simulation. Finalize it first.`)
        const made = await post<SimulationDetail>(`/scenarios/${s.id}/simulate`)
        ids.push(made.id)
      } else {
        ids.push(sim.id)
        sim = undefined
      }
    }
    const c = await post<Comparison>('/comparisons', { simulation_ids: ids })
    nav(`/compare/${c.id}`)
  })

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">Intervention Planner</h1>
      <p className="max-w-3xl text-sm text-slate-400">
        An intervention is a <b>new version of a scenario</b> with modifications: a bigger capacity, a backup supply, a new connection, a changed
        dependency strength, less demand, or a recovery event. Each version keeps its own saved simulation, and your environment is never changed.
        Benefits shown here are <b>modelled</b>; cost, physical feasibility and operations are not modelled.
      </p>

      {error && <div className="rounded-xl border border-danger/40 bg-danger/10 p-3 text-sm text-red-400">{error}</div>}
      {!scenarios && !error && <p className="text-slate-400">Loading…</p>}
      {scenarios && lineages.length === 0 && (
        <div className="rounded-xl border border-dashed border-white/20 bg-card p-8 text-center">
          <p className="font-medium">No scenarios yet</p>
          <p className="mt-1 text-sm text-slate-400">Create or add sample scenarios in <Link to="/scenarios" className="text-accent underline">Scenarios</Link> first.</p>
        </div>
      )}

      {current && (
        <>
          <div className="flex flex-wrap items-center gap-3">
            <select className={`${inputClass} w-80`} value={current.key} aria-label="Scenario" onChange={(e) => { setLineage(e.target.value); setPicked([]) }}>
              {lineages.map((l) => <option key={l.key} value={l.key}>{l.list[0].name} · {l.list[0].environment_name} ({l.list.length} version{l.list.length > 1 ? 's' : ''})</option>)}
            </select>
            <button className={btnPrimary} disabled={busy || chosen.length < 2} onClick={compare}>
              Compare {chosen.length || ''} selected versions
            </button>
            <span className="text-xs text-slate-400">The lowest version you tick is the reference. Versions without a simulation are run for you.</span>
          </div>

          <div className="overflow-x-auto rounded-xl border border-white/10" tabIndex={0} role="region" aria-label="Scrollable table">
            <table className="w-full min-w-190 text-left text-sm">
              <thead className="bg-surface text-xs uppercase tracking-wide text-slate-400">
                <tr><th className="px-3 py-2" /><th className="px-3 py-2">Version</th><th className="px-3 py-2">Interventions</th><th className="px-3 py-2">Events</th><th className="px-3 py-2">Latest simulation</th><th className="px-3 py-2" /></tr>
              </thead>
              <tbody>
                {current.list.map((s) => {
                  const sim = latestSim(s.id)
                  const selectable = Boolean(sim) || s.status === 'final'
                  return (
                    <tr key={s.id} className="border-t border-white/5 align-top">
                      <td className="px-3 py-2"><input type="checkbox" checked={picked.includes(s.id)} disabled={!selectable} aria-label={`Select version ${s.version}`} onChange={() => toggle(s.id)} /></td>
                      <td className="px-3 py-2 font-medium">v{s.version} <span className={`ml-1 rounded-full px-2 py-0.5 text-xs ${s.status === 'final' ? 'bg-ok/15 text-ok' : 'bg-warn/15 text-warn'}`}>{s.status}</span></td>
                      <td className="px-3 py-2 text-xs text-slate-300">
                        {s.modification_labels.length === 0 ? <span className="text-slate-400">None (baseline)</span>
                          : <ul className="list-disc space-y-0.5 pl-4">{s.modification_labels.map((m, i) => <li key={i}>{m}</li>)}</ul>}
                      </td>
                      <td className="px-3 py-2 text-xs text-slate-400">{s.events.length}</td>
                      <td className="px-3 py-2 text-xs">
                        {sim?.metrics ? <Link to={`/results/${sim.id}`} className="hover:text-accent">#{sim.id} · score <b className="text-accent">{score(sim.metrics.impact_score)}</b> · {sim.metrics.affected_nodes} affected</Link>
                          : <span className="text-slate-400">not run</span>}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-right">
                        <Link to={`/scenarios/${s.id}`} className={btn}>Open</Link>{' '}
                        {s.status === 'final' && <button className={btn} disabled={busy} onClick={() => run(s)}>Run</button>}{' '}
                        <button className={btn} disabled={busy} onClick={() => newVersion(s)}>New intervention version</button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-slate-400">
            Workflow: <b>New intervention version</b> → add interventions in the editor → Finalize → Run → tick the baseline and your versions → Compare.
            Archived scenarios are not listed.
          </p>
        </>
      )}
    </div>
  )
}