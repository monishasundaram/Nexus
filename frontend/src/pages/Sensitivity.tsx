import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, del, formatDate, post } from '../api/client'
import { btn, btnDanger, inputClass } from '../components/formStyles'
import McBuilder from '../sensitivity/McBuilder'
import { num3 } from '../sensitivity/helpers'
import SweepBuilder from '../sensitivity/SweepBuilder'
import type { AnalysisSummary, MonteCarloBody, ParamCatalog, Scenario, SweepBody } from '../types'

type Tab = 'sweep' | 'monte_carlo'

export default function Sensitivity() {
  const nav = useNavigate()
  const [scenarios, setScenarios] = useState<Scenario[] | null>(null)
  const [history, setHistory] = useState<AnalysisSummary[] | null>(null)
  const [scenarioId, setScenarioId] = useState<number | null>(null)
  const [catalog, setCatalog] = useState<ParamCatalog | null>(null)
  const [tab, setTab] = useState<Tab>('sweep')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const loadHistory = () => api<AnalysisSummary[]>('/analyses?limit=50').then(setHistory).catch((e: Error) => setError(e.message))

  useEffect(() => {
    let cancelled = false
    Promise.all([api<Scenario[]>('/scenarios'), api<AnalysisSummary[]>('/analyses?limit=50')])
      .then(([sc, hist]) => {
        if (cancelled) return
        const finals = sc.filter((s) => s.status === 'final' && !s.is_archived)
        setScenarios(finals)
        setHistory(hist)
        setScenarioId(finals[0]?.id ?? null)
      })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    if (scenarioId === null) return
    let cancelled = false
    api<ParamCatalog>(`/scenarios/${scenarioId}/parameters`)
      .then((c) => { if (!cancelled) { setCatalog(c); setError(null) } })
      .catch((e: Error) => { if (!cancelled) { setCatalog(null); setError(e.message) } })
    return () => { cancelled = true }
  }, [scenarioId])

  const selected = useMemo(() => scenarios?.find((s) => s.id === scenarioId) ?? null, [scenarios, scenarioId])

  async function run(path: string, body: SweepBody | MonteCarloBody) {
    if (scenarioId === null) return
    setBusy(true)
    setError(null)
    try {
      const made = await post<{ id: number }>(`/scenarios/${scenarioId}/${path}`, body)
      nav(`/sensitivity/${made.id}`)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'The analysis failed.')
      void loadHistory()
    } finally {
      setBusy(false)
    }
  }

  async function remove(id: number) {
    if (!window.confirm('Delete this analysis? The scenario and simulations are not affected.')) return
    try {
      await del(`/analyses/${id}`)
      await loadHistory()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete.')
    }
  }

  if (scenarios === null && !error) return <div className="text-slate-400">Loading…</div>

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-xl font-semibold">Sensitivity &amp; uncertainty analysis</h1>
        <p className="mt-1 max-w-3xl text-sm text-slate-400">
          Find out how much the modelled impact depends on an uncertain input. Every number comes from real runs of the
          deterministic simulation engine on a frozen copy of the scenario you pick. Educational model with synthetic data.
        </p>
      </header>

      {error && <div className="rounded-md border border-danger/40 bg-danger/10 p-3 text-sm text-red-200">{error}</div>}

      {scenarios && scenarios.length === 0 ? (
        <div className="rounded-xl border border-white/10 bg-card p-6 text-sm text-slate-300">
          Analyses need a finalized scenario version so they stay tied to an exact version.{' '}
          <Link to="/scenarios" className="text-accent underline">Open the scenario library</Link> to create or finalize one.
        </div>
      ) : (
        <section className="space-y-4 rounded-xl border border-white/10 bg-surface p-4">
          <label className="block max-w-xl text-xs text-slate-400">
            Scenario (final versions only)
            <select className={`${inputClass} mt-1`} value={scenarioId ?? ''} onChange={(e) => setScenarioId(Number(e.target.value))}>
              {scenarios?.map((s) => <option key={s.id} value={s.id}>{s.name} · v{s.version}</option>)}
            </select>
          </label>
          {selected?.modifications && selected.modifications.length > 0 && (
            <p className="text-xs text-slate-400">This version includes {selected.modifications.length} intervention(s); added nodes and connections can be varied too.</p>
          )}

          <div className="flex gap-2" role="tablist">
            {([['sweep', 'One-at-a-time sweep'], ['monte_carlo', 'Monte Carlo (optional)']] as [Tab, string][]).map(([k, label]) => (
              <button key={k} role="tab" aria-selected={tab === k}
                className={`rounded-md px-3 py-1.5 text-sm ${tab === k ? 'bg-accent/20 text-accent' : 'text-slate-400 hover:bg-white/5'}`}
                onClick={() => setTab(k)}>{label}</button>
            ))}
          </div>

          {!catalog ? <div className="text-sm text-slate-400">Loading parameters…</div>
            : tab === 'sweep'
              ? <SweepBuilder key={`s${scenarioId}`} catalog={catalog} busy={busy} onRun={(b) => void run('sensitivity', b)} />
              : <McBuilder key={`m${scenarioId}`} catalog={catalog} busy={busy} onRun={(b) => void run('monte-carlo', b)} />}
        </section>
      )}

      <section className="space-y-2">
        <h2 className="text-sm font-medium">Saved analyses</h2>
        {history && history.length === 0 && <p className="text-sm text-slate-400">No analyses yet. Run one above.</p>}
        <ul className="space-y-2">
          {history?.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/10 bg-card p-3 text-sm">
              <div>
                <Link to={`/sensitivity/${a.id}`} className="font-medium text-accent hover:underline">
                  {a.kind === 'sweep' ? 'Sweep' : 'Monte Carlo'} #{a.id}
                </Link>{' '}
                <span className="text-slate-400">· {a.scenario_name} v{a.scenario_version} · {formatDate(a.created_at)}</span>
                <div className="text-xs text-slate-400">
                  {a.status === 'failed' ? <span className="text-red-400">Failed: {a.error_summary}</span>
                    : a.headline && a.kind === 'sweep'
                      ? `${a.headline.parameters} parameter(s), ${a.headline.runs} runs. Widest tested range: ${a.headline.top_parameter ?? '—'}`
                      : a.headline && `${a.headline.parameters} parameter(s), ${a.headline.runs} runs, seed ${a.headline.seed}. Mean impact score ${num3(a.headline.score_mean ?? 0)} (5th–95th percentile ${num3(a.headline.score_p5 ?? 0)}–${num3(a.headline.score_p95 ?? 0)})`}
                </div>
              </div>
              <button className={`${btn} ${btnDanger}`} onClick={() => void remove(a.id)}>Delete</button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
