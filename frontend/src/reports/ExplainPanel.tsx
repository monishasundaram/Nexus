import { useEffect, useState } from 'react'
import { api, post } from '../api/client'
import { btn, btnPrimary, inputClass } from '../components/formStyles'
import type { ComparisonSummary, ExplainKind, ExplainRecord, ExplainStatus, NodeResult } from '../types'
import {
  compatibleComparisons, EXPLAIN_KINDS, explainBody, MAX_QUESTION_CHARS, MODE_LABEL, refLabel, type AskState,
} from './helpers'

export function Answer({ rec }: { rec: ExplainRecord }) {
  return (
    <div className="space-y-2 rounded-lg border border-white/10 bg-surface p-3 text-sm">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <b className="text-slate-200">{rec.question}</b>
        <span className={`rounded-full px-2 py-0.5 ${rec.mode === 'ai' ? 'bg-plasma/20 text-violet-300' : 'bg-white/10 text-slate-300'}`}>
          {MODE_LABEL[rec.mode]}
        </span>
      </div>
      {rec.notes.map((n, i) => <p key={i} className="rounded-md border border-warn/40 bg-warn/10 px-2 py-1 text-xs text-amber-200">{n}</p>)}
      {rec.paragraphs.map((p, i) => (
        <p key={i} className="text-slate-200">
          {p.text}{' '}
          {p.refs.length > 0 && <span className="text-xs text-accent" title="The numbered facts this sentence comes from">{refLabel(p.refs)}</span>}
        </p>
      ))}
      {rec.facts.length > 0 && (
        <details className="text-xs text-slate-400">
          <summary className="cursor-pointer">Facts used ({rec.facts.length})</summary>
          <ul className="mt-1 space-y-1">
            {rec.facts.map((f) => <li key={f.ref}><span className="text-accent">{f.ref}</span> {f.text}</li>)}
          </ul>
        </details>
      )}
    </div>
  )
}

interface Props {
  simId: number
  nodes: NodeResult[]
}

export default function ExplainPanel({ simId, nodes }: Props) {
  const [status, setStatus] = useState<ExplainStatus | null>(null)
  const [history, setHistory] = useState<ExplainRecord[]>([])
  const [comparisons, setComparisons] = useState<ComparisonSummary[]>([])
  const [current, setCurrent] = useState<ExplainRecord | null>(null)
  const [ask, setAsk] = useState<AskState>({ nodeId: null, comparisonId: null, question: '', useAi: false })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([
      api<ExplainStatus>('/explain/status'),
      api<ExplainRecord[]>(`/simulations/${simId}/explanations`),
      api<ComparisonSummary[]>('/comparisons'),
    ])
      .then(([s, h, c]) => {
        if (cancelled) return
        setStatus(s)
        setHistory(h)
        setComparisons(compatibleComparisons(c, simId))
      })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [simId])

  const ordered = [...nodes].sort((a, b) => (a.impact === 'none' ? 1 : 0) - (b.impact === 'none' ? 1 : 0) || a.name.localeCompare(b.name))

  async function run(kind: ExplainKind) {
    const { body, error: problem } = explainBody(kind, ask)
    if (!body) return setError(problem)
    setBusy(true)
    setError(null)
    try {
      const rec = await post<ExplainRecord>(`/simulations/${simId}/explain`, body)
      setCurrent(rec)
      setHistory((h) => [rec, ...h])
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not explain.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="mt-6 space-y-3 rounded-xl border border-white/10 bg-card p-4">
      <div>
        <h2 className="font-medium">Explain this result</h2>
        <p className="text-xs text-slate-400">
          Every explanation is built from numbered facts taken from the stored results. Nothing here changes the simulation.
          The impact score is a modelled index, not a probability.
        </p>
      </div>

      <div className="grid gap-3 md:grid-cols-2">
        <label className="text-xs text-slate-400">Node (for “Why was a node affected?”)
          <select className={`${inputClass} mt-1`} value={ask.nodeId ?? ''}
            onChange={(e) => setAsk({ ...ask, nodeId: e.target.value === '' ? null : Number(e.target.value) })}>
            <option value="">Choose a node…</option>
            {ordered.map((n) => <option key={n.node_id} value={n.node_id}>{n.name}{n.impact === 'none' ? ' (not affected)' : ` (${n.impact})`}</option>)}
          </select>
        </label>
        <label className="text-xs text-slate-400">Comparison (for “Explain a comparison”)
          <select className={`${inputClass} mt-1`} value={ask.comparisonId ?? ''} disabled={comparisons.length === 0}
            onChange={(e) => setAsk({ ...ask, comparisonId: e.target.value === '' ? null : Number(e.target.value) })}>
            <option value="">{comparisons.length === 0 ? 'No saved comparison includes this simulation' : 'Choose a comparison…'}</option>
            {comparisons.map((c) => <option key={c.id} value={c.id}>#{c.id}: {c.labels.join(' vs ')}</option>)}
          </select>
        </label>
      </div>

      <div className="flex flex-wrap gap-2">
        {EXPLAIN_KINDS.map((k) => (
          <button key={k.kind} className={btn} disabled={busy} onClick={() => void run(k.kind)}>{k.label}</button>
        ))}
      </div>

      {status?.enabled ? (
        <div className="space-y-2 rounded-lg border border-white/10 bg-surface p-3">
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={ask.useAi} onChange={(e) => setAsk({ ...ask, useAi: e.target.checked })} />
            Let the AI word the built-in explanations above (its numbers are checked against the facts)
          </label>
          <textarea className={inputClass} rows={2} maxLength={MAX_QUESTION_CHARS} placeholder="Or ask your own question about this result…"
            value={ask.question} onChange={(e) => setAsk({ ...ask, question: e.target.value })} />
          <div className="flex items-center gap-3">
            <button className={btnPrimary} disabled={busy} onClick={() => void run('question')}>{busy ? 'Thinking…' : 'Ask AI'}</button>
            <span className="text-xs text-slate-400">Only the numbered facts of this result are sent to the AI provider. An answer that adds numbers or cites no fact is discarded.</span>
          </div>
        </div>
      ) : (
        <p className="text-xs text-slate-400">
          The optional AI assistant is off, so the built-in explanations are used. Everything above works without it.
        </p>
      )}

      {error && <div className="rounded-md border border-danger/40 bg-danger/10 p-2 text-sm text-red-200">{error}</div>}
      {current && <Answer rec={current} />}

      {history.length > 0 && (
        <details className="text-xs">
          <summary className="cursor-pointer text-slate-300">Earlier explanations ({history.length})</summary>
          <ul className="mt-2 space-y-1">
            {history.map((h) => (
              <li key={h.id}>
                <button className="text-left text-accent hover:underline" onClick={() => setCurrent(h)}>{h.question}</button>
                <span className="text-slate-400"> · {MODE_LABEL[h.mode]}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  )
}
