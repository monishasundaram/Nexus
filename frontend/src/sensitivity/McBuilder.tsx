import { useState } from 'react'
import Field from '../components/Field'
import { btn, btnPrimary, inputClass } from '../components/formStyles'
import type { MonteCarloBody, ParamCatalog, ParamKind } from '../types'
import {
  buildMcBody, KIND_LABEL, KIND_ORDER, makeMcRow, MAX_MC_RUNS, MAX_PARAMS, MIN_MC_RUNS, targetOptions, type McDraft,
} from './helpers'

interface Props {
  catalog: ParamCatalog
  busy: boolean
  onRun: (body: MonteCarloBody) => void
}

export default function McBuilder({ catalog, busy, onRun }: Props) {
  const [seed, setSeed] = useState('42')
  const [runs, setRuns] = useState('200')
  const [rows, setRows] = useState<McDraft[]>(() => [makeMcRow(catalog, 'capacity')])
  const { body, errors } = buildMcBody(seed, runs, rows)
  const update = (i: number, next: McDraft) => setRows((rs) => rs.map((r, j) => (j === i ? next : r)))

  return (
    <div className="space-y-4">
      <p className="rounded-md border border-warn/40 bg-warn/10 p-2 text-xs text-amber-200">
        The distributions below are <b>assumptions you choose</b>. They are not measured data, and the results are not
        real-world probabilities. If you have no defensible range for an input, use the one-at-a-time sweep instead.
      </p>

      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Random seed (same seed and inputs = same results)">
          <input className={inputClass} inputMode="numeric" value={seed} onChange={(e) => setSeed(e.target.value)} />
        </Field>
        <Field label={`Number of runs (${MIN_MC_RUNS} to ${MAX_MC_RUNS})`}>
          <input className={inputClass} inputMode="numeric" value={runs} onChange={(e) => setRuns(e.target.value)} />
        </Field>
      </div>

      {rows.map((row, i) => {
        const options = targetOptions(row.kind, catalog)
        const current = options.find((o) => o.id === row.targetId)?.current
        return (
          <div key={i} className="space-y-3 rounded-lg border border-white/10 bg-card p-3">
            <div className="grid gap-3 md:grid-cols-[1fr_2fr_auto]">
              <Field label="What to vary">
                <select className={inputClass} value={row.kind}
                  onChange={(e) => update(i, makeMcRow(catalog, e.target.value as ParamKind))}>
                  {KIND_ORDER.map((k) => <option key={k} value={k}>{KIND_LABEL[k]}</option>)}
                </select>
              </Field>
              <Field label="Target">
                <select className={inputClass} value={row.targetId ?? ''} disabled={options.length === 0}
                  onChange={(e) => update(i, makeMcRow(catalog, row.kind, Number(e.target.value)))}>
                  {options.length === 0 && <option value="">Nothing of this kind in the scenario</option>}
                  {options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
                </select>
              </Field>
              <div className="flex items-end">
                <button className={btn} disabled={rows.length === 1}
                  onClick={() => setRows((rs) => rs.filter((_, j) => j !== i))}>Remove</button>
              </div>
            </div>
            {current && <p className="text-xs text-slate-400">Current value in this scenario: <b className="text-slate-200">{current}</b></p>}
            <div className="grid gap-3 sm:grid-cols-4">
              <Field label="Distribution">
                <select className={inputClass} value={row.type}
                  onChange={(e) => update(i, { ...row, type: e.target.value as McDraft['type'] })}>
                  <option value="triangular">Triangular (low, most likely, high)</option>
                  <option value="uniform">Uniform (low, high)</option>
                </select>
              </Field>
              <Field label="Low">
                <input className={inputClass} inputMode="decimal" value={row.low} onChange={(e) => update(i, { ...row, low: e.target.value })} />
              </Field>
              {row.type === 'triangular' && (
                <Field label="Most likely (mode)">
                  <input className={inputClass} inputMode="decimal" value={row.mode} onChange={(e) => update(i, { ...row, mode: e.target.value })} />
                </Field>
              )}
              <Field label="High">
                <input className={inputClass} inputMode="decimal" value={row.high} onChange={(e) => update(i, { ...row, high: e.target.value })} />
              </Field>
            </div>
          </div>
        )
      })}

      <div className="flex flex-wrap items-center gap-3">
        <button className={btn} disabled={rows.length >= MAX_PARAMS}
          onClick={() => setRows((rs) => [...rs, makeMcRow(catalog, 'capacity')])}>+ Add parameter</button>
        <button className={btnPrimary} disabled={busy || body === null} onClick={() => body && onRun(body)}>
          {busy ? 'Running…' : 'Run Monte Carlo'}
        </button>
        <span className="text-xs text-slate-400">Every run draws all parameters together.</span>
      </div>
      {errors.length > 0 && (
        <ul className="list-disc space-y-0.5 rounded-md border border-warn/40 bg-warn/10 py-2 pl-7 pr-2 text-xs text-amber-200">
          {errors.map((e, i) => <li key={i}>{e}</li>)}
        </ul>
      )}
    </div>
  )
}
