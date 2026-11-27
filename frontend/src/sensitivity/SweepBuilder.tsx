import { useState } from 'react'
import Field from '../components/Field'
import { btn, btnPrimary, inputClass } from '../components/formStyles'
import type { ParamCatalog, ParamKind, SweepBody } from '../types'
import {
  buildSweepBody, fillValues, KIND_LABEL, KIND_ORDER, makeSweepRow, MAX_PARAMS, MAX_SWEEP_RUNS, targetOptions,
  type SweepDraft,
} from './helpers'

interface Props {
  catalog: ParamCatalog
  busy: boolean
  onRun: (body: SweepBody) => void
}

export default function SweepBuilder({ catalog, busy, onRun }: Props) {
  const [rows, setRows] = useState<SweepDraft[]>(() => [makeSweepRow(catalog, 'capacity')])
  const { body, errors, runs } = buildSweepBody(rows)
  const update = (i: number, next: SweepDraft) => setRows((rs) => rs.map((r, j) => (j === i ? next : r)))

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-400">
        Change one input at a time over a list of values. Each value is a full run of the simulation engine; every other
        input stays as it is in the scenario.
      </p>

      {rows.map((row, i) => {
        const options = targetOptions(row.kind, catalog)
        const current = options.find((o) => o.id === row.targetId)?.current
        return (
          <div key={i} className="space-y-3 rounded-lg border border-white/10 bg-card p-3">
            <div className="grid gap-3 md:grid-cols-[1fr_2fr_auto]">
              <Field label="What to vary">
                <select className={inputClass} value={row.kind}
                  onChange={(e) => update(i, makeSweepRow(catalog, e.target.value as ParamKind))}>
                  {KIND_ORDER.map((k) => <option key={k} value={k}>{KIND_LABEL[k]}</option>)}
                </select>
              </Field>
              <Field label="Target">
                <select className={inputClass} value={row.targetId ?? ''} disabled={options.length === 0}
                  onChange={(e) => update(i, makeSweepRow(catalog, row.kind, Number(e.target.value)))}>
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

            <div className="grid items-end gap-3 sm:grid-cols-[1fr_1fr_1fr_auto]">
              <Field label="From">
                <input className={inputClass} inputMode="decimal" value={row.from} onChange={(e) => update(i, { ...row, from: e.target.value })} />
              </Field>
              <Field label="To">
                <input className={inputClass} inputMode="decimal" value={row.to} onChange={(e) => update(i, { ...row, to: e.target.value })} />
              </Field>
              <Field label="Number of values">
                <input className={inputClass} inputMode="numeric" value={row.steps} onChange={(e) => update(i, { ...row, steps: e.target.value })} />
              </Field>
              <button className={btn} onClick={() => update(i, fillValues(row))}>Fill evenly</button>
            </div>
            <Field label="Values to test (comma separated, you can edit this list)">
              <input className={inputClass} value={row.valuesText} onChange={(e) => update(i, { ...row, valuesText: e.target.value })} />
            </Field>
          </div>
        )
      })}

      <div className="flex flex-wrap items-center gap-3">
        <button className={btn} disabled={rows.length >= MAX_PARAMS}
          onClick={() => setRows((rs) => [...rs, makeSweepRow(catalog, 'capacity')])}>+ Add parameter</button>
        <button className={btnPrimary} disabled={busy || body === null} onClick={() => body && onRun(body)}>
          {busy ? 'Running…' : 'Run sweep'}
        </button>
        <span className="text-xs text-slate-400">{runs} engine runs (limit {MAX_SWEEP_RUNS}, includes 1 baseline run)</span>
      </div>
      {errors.length > 0 && (
        <ul className="list-disc space-y-0.5 rounded-md border border-warn/40 bg-warn/10 py-2 pl-7 pr-2 text-xs text-amber-200">
          {errors.map((e, i) => <li key={i}>{e}</li>)}
        </ul>
      )}
    </div>
  )
}
