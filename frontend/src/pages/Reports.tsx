import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, del, formatDate, post } from '../api/client'
import { btn, btnDanger, btnPrimary, inputClass } from '../components/formStyles'
import { formatBytes } from '../reports/helpers'
import ReportView from '../reports/ReportView'
import type { ReportDoc, ReportFormat, ReportRecord, SimulationRow } from '../types'

const FORMATS: [ReportFormat, string][] = [['pdf', 'PDF'], ['json', 'JSON'], ['csv', 'CSV (node table)']]

export default function Reports() {
  const [params, setParams] = useSearchParams()
  const [wanted] = useState(() => Number(params.get('sim')))
  const [sims, setSims] = useState<SimulationRow[] | null>(null)
  const [simId, setSimId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    api<SimulationRow[]>('/simulations')
      .then((rows) => {
        if (cancelled) return
        const done = rows.filter((r) => r.status === 'completed')
        setSims(done)
        setSimId(done.find((r) => r.id === wanted)?.id ?? done[0]?.id ?? null)
      })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [wanted])

  if (sims === null && !error) return <div className="text-slate-400">Loading…</div>

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-xl font-semibold">Reports</h1>
        <p className="mt-1 max-w-3xl text-sm text-slate-400">
          A report is built from the stored results of one completed simulation: its events, metrics, affected nodes,
          dependency traces, any comparisons and sensitivity analyses on the same scenario version, warnings and limitations.
          Nothing is added that is not in the stored data.
        </p>
      </header>

      {error && <div className="rounded-md border border-danger/40 bg-danger/10 p-3 text-sm text-red-200">{error}</div>}

      {sims && sims.length === 0 ? (
        <div className="rounded-xl border border-white/10 bg-card p-6 text-sm text-slate-300">
          There are no completed simulations yet. Run a scenario first, then come back to create a report.
        </div>
      ) : (
        <label className="block max-w-2xl text-xs text-slate-400">
          Simulation
          <select className={`${inputClass} mt-1`} value={simId ?? ''}
            onChange={(e) => { setSimId(Number(e.target.value)); setParams({ sim: e.target.value }) }}>
            {sims?.map((s) => <option key={s.id} value={s.id}>#{s.id} · {s.scenario_name} v{s.scenario_version} · {formatDate(s.started_at)}</option>)}
          </select>
        </label>
      )}

      {simId !== null && <ReportPanel key={simId} simId={simId} />}
    </div>
  )
}

function ReportPanel({ simId }: { simId: number }) {
  const [doc, setDoc] = useState<ReportDoc | null>(null)
  const [saved, setSaved] = useState<ReportRecord[]>([])
  const [busy, setBusy] = useState<ReportFormat | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([api<ReportDoc>(`/simulations/${simId}/report`), api<ReportRecord[]>(`/simulations/${simId}/reports`)])
      .then(([d, list]) => { if (!cancelled) { setDoc(d); setSaved(list) } })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [simId])

  async function generate(format: ReportFormat) {
    setBusy(format)
    setError(null)
    try {
      const rec = await post<ReportRecord>(`/simulations/${simId}/reports`, { format })
      setSaved((s) => [rec, ...s])
      window.location.assign(rec.download_url)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not generate the report.')
    } finally {
      setBusy(null)
    }
  }

  async function remove(id: number) {
    if (!window.confirm('Delete this saved report file? The simulation is not affected.')) return
    try {
      await del(`/reports/${id}`)
      setSaved((s) => s.filter((r) => r.id !== id))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete.')
    }
  }

  return (
    <div className="space-y-4">
      {error && <div className="rounded-md border border-danger/40 bg-danger/10 p-3 text-sm text-red-200">{error}</div>}
      <section className="space-y-3 rounded-xl border border-white/10 bg-surface p-4">
        <div className="flex flex-wrap items-center gap-2">
          {FORMATS.map(([f, label]) => (
            <button key={f} className={f === 'pdf' ? btnPrimary : btn} disabled={busy !== null || doc === null} onClick={() => void generate(f)}>
              {busy === f ? 'Generating…' : `Download ${label}`}
            </button>
          ))}
          <span className="text-xs text-slate-400">The file is saved on the server exactly as downloaded.</span>
        </div>
        <p className="text-xs text-slate-500">
          The PDF uses a built-in font that covers Western European text only; other scripts show as “?” in the PDF. JSON and CSV keep every character.
        </p>
        {saved.length > 0 && (
          <ul className="space-y-1 text-xs">
            {saved.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center gap-2 rounded-md border border-white/10 bg-card px-2 py-1">
                <span className="font-medium uppercase">{r.format}</span>
                <span className="text-slate-400">{formatDate(r.created_at)} · {formatBytes(r.size_bytes)}</span>
                {r.available
                  ? <a className="text-accent underline" href={r.download_url}>Download again</a>
                  : <span className="text-warn">File missing; generate it again</span>}
                <button className={`${btn} ${btnDanger} ml-auto`} onClick={() => void remove(r.id)}>Delete</button>
              </li>
            ))}
          </ul>
        )}
      </section>
      {!doc && !error && <div className="text-slate-400">Building the report…</div>}
      {doc && <ReportView report={doc} />}
    </div>
  )
}
