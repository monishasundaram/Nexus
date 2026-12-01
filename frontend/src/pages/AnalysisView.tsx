import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, formatDate } from '../api/client'
import McView from '../sensitivity/McView'
import SweepView from '../sensitivity/SweepView'
import type { Analysis } from '../types'

export default function AnalysisView() {
  const { analysisId } = useParams()
  return <Loader key={analysisId} id={Number(analysisId)} />
}

function Loader({ id }: { id: number }) {
  const [data, setData] = useState<Analysis | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    let cancelled = false
    api<Analysis>(`/analyses/${id}`)
      .then((a) => { if (!cancelled) setData(a) })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [id])
  if (error)
    return (
      <div className="rounded-xl border border-danger/40 bg-danger/10 p-4 text-red-400">
        {error} <Link to="/sensitivity" className="underline">Back to sensitivity analysis</Link>
      </div>
    )
  if (!data) return <div className="text-slate-400">Loading…</div>
  return <View a={data} />
}

function View({ a }: { a: Analysis }) {
  const r = a.result
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link to="/sensitivity" className="text-sm text-slate-400 hover:text-accent">← Sensitivity analysis</Link>
        <h1 className="text-xl font-semibold">{a.kind === 'sweep' ? 'Sensitivity sweep' : 'Monte Carlo analysis'} #{a.id}</h1>
        <span className="text-xs text-slate-400">
          {a.scenario.name} v{a.scenario_version} · {a.environment.name} · model v{a.model_version} · {formatDate(a.created_at)}
        </span>
      </div>

      <p className="rounded-md border border-white/10 bg-card p-3 text-xs text-slate-300">
        Educational model with synthetic data, not a validated forecast. This analysis ran on a frozen copy of the scenario
        version and its graph, so later edits do not change it. The impact score is a modelled index, not a probability.
      </p>

      {a.status === 'failed' || r === null ? (
        <div className="rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm text-red-200">
          This analysis did not complete: {a.error_summary ?? 'unknown reason'}. No results were stored.
        </div>
      ) : r.kind === 'sweep' ? (
        <SweepView result={r} nodes={a.nodes} />
      ) : (
        <McView result={r} nodes={a.nodes} />
      )}
    </div>
  )
}
