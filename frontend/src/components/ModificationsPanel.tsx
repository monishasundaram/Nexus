import { useEffect, useMemo, useState } from 'react'
import { api, post, put } from '../api/client'
import { CATEGORIES, RELATIONSHIPS, type Category, type EnvironmentDetail, type Modification, type Relationship, type Scenario, type ScenarioIssue, type ScenarioValidationReport } from '../types'
import { buildModification, emptyForm, MOD_KINDS, refValue, type ModForm, type ModKind } from '../scenarios/modifications'
import Field from './Field'
import { btn, btnPrimary, inputClass } from './formStyles'

const TONE = { error: 'border-danger/50 bg-danger/10 text-red-200', warning: 'border-warn/50 bg-warn/10 text-amber-200', info: 'border-white/15 bg-white/5 text-slate-300' } as const

export default function ModificationsPanel({ scenarioId, status }: { scenarioId: number; status: 'draft' | 'final' }) {
  const [scenario, setScenario] = useState<Scenario | null>(null)
  const [env, setEnv] = useState<EnvironmentDetail | null>(null)
  const [issues, setIssues] = useState<ScenarioIssue[]>([])
  const [form, setForm] = useState<ModForm>(emptyForm())
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const locked = status === 'final'

  const [tick, setTick] = useState(0)

  useEffect(() => {
    let cancelled = false
    api<Scenario>(`/scenarios/${scenarioId}`)
      .then(async (s) => {
        const [e, report] = await Promise.all([
          api<EnvironmentDetail>(`/environments/${s.environment_id}`),
          post<ScenarioValidationReport>(`/scenarios/${scenarioId}/validate`),
        ])
        if (cancelled) return
        setScenario(s)
        setEnv(e)
        setIssues(report.issues.filter((i) => i.code.startsWith('mod_')))
      })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [scenarioId, status, tick])

  const mods: Modification[] = scenario?.modifications ?? []
  const nodes = useMemo(() => [...(env?.nodes ?? [])].sort((a, b) => a.name.localeCompare(b.name)), [env])
  const addedKeys = mods.filter((m) => m.type === 'add_node').map((m) => m.key)
  const addedNodes = mods.flatMap((m) => (m.type === 'add_node' ? [{ key: m.key, name: m.name }] : []))
  const nodeName = (id: number) => nodes.find((n) => n.id === id)?.name ?? `#${id}`
  const edgeOptions = (env?.edges ?? []).map((e) => ({ id: e.id, label: `${nodeName(e.source_id)} → ${nodeName(e.destination_id)} (${e.relationship_type} ${e.strength})` }))

  async function save(next: Modification[]) {
    setBusy(true)
    setError(null)
    try {
      await put(`/scenarios/${scenarioId}/modifications`, { modifications: next })
      setTick((t) => t + 1)
      return true
    } catch (e) {
      setError((e as Error).message)
      return false
    } finally {
      setBusy(false)
    }
  }

  async function add() {
    let mod: Modification
    try {
      mod = buildModification(form, addedKeys)
    } catch (e) {
      setError((e as Error).message)
      return
    }
    if (await save([...mods, mod])) {
      setForm(emptyForm(form.kind))
      setOpen(false)
    }
  }

  const set = (patch: Partial<ModForm>) => setForm((f) => ({ ...f, ...patch }))
  const pickEdge = (id: string) => {
    const e = env?.edges.find((x) => String(x.id) === id)
    set({ edge: id, strength: e ? String(e.strength) : form.strength, relType: (e?.relationship_type ?? form.relType) as Relationship })
  }

  if (!scenario || !env) return <section className="rounded-xl border border-white/10 bg-card p-3 text-xs text-slate-400">{error ?? 'Loading interventions…'}</section>

  const nodeSelect = (value: string, onChange: (v: string) => void) => (
    <select className={inputClass} value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">Choose a node…</option>
      {nodes.map((n) => <option key={n.id} value={n.id}>{n.name} ({n.category})</option>)}
    </select>
  )
  const refSelect = (value: string, onChange: (v: string) => void) => (
    <select className={inputClass} value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">Choose a node…</option>
      {nodes.map((n) => <option key={n.id} value={refValue(n.id)}>{n.name}</option>)}
      {addedNodes.map((n) => <option key={n.key} value={refValue(n.key)}>{n.name} (new)</option>)}
    </select>
  )

  return (
    <section className="space-y-2 rounded-xl border border-white/10 bg-card p-3">
      <h2 className="font-medium">Interventions ({mods.length})</h2>
      <p className="text-xs text-slate-400">
        Modifications change a <b>copy</b> of the environment when this version is simulated. The saved environment is never changed.
        Effects are modelled only: cost, physical feasibility and operations are not.
      </p>

      {mods.length === 0 && <p className="text-xs text-slate-400">None. This version simulates the environment as it is.</p>}
      <ul className="space-y-1">
        {scenario.modification_labels.map((label, i) => (
          <li key={i} className="flex items-start justify-between gap-2 rounded-md bg-surface px-2 py-1 text-xs text-slate-200">
            <span>{label}</span>
            {!locked && <button className="shrink-0 text-red-400 hover:underline" disabled={busy}
              onClick={() => save(mods.filter((_, j) => j !== i))}>Remove</button>}
          </li>
        ))}
      </ul>

      {issues.length > 0 && (
        <ul className="space-y-1">
          {issues.map((i, k) => <li key={k} className={`rounded-md border px-2 py-1 text-xs ${TONE[i.level]}`}>{i.message}</li>)}
        </ul>
      )}
      {error && <p className="text-xs text-red-400">{error}</p>}

      {locked ? (
        <p className="text-xs text-slate-400">This version is final. Create a new version to change its interventions.</p>
      ) : open ? (
        <div className="space-y-2 rounded-md border border-white/10 p-2">
          <Field label="What do you want to change?">
            <select className={inputClass} value={form.kind} onChange={(e) => { setForm(emptyForm(e.target.value as ModKind)); setError(null) }}>
              {MOD_KINDS.map((k) => <option key={k.kind} value={k.kind}>{k.label}</option>)}
            </select>
          </Field>
          <p className="text-[11px] text-slate-400">{MOD_KINDS.find((k) => k.kind === form.kind)?.help}</p>

          {(form.kind === 'set_capacity' || form.kind === 'reduce_demand') && (
            <>
              <Field label="Node">{nodeSelect(form.node, (v) => set({ node: v }))}</Field>
              <Field label={form.kind === 'set_capacity' ? 'New capacity' : 'Reduce demand by (%)'}>
                <input type="number" min={0} step="any" className={inputClass} value={form.value} onChange={(e) => set({ value: e.target.value })} />
              </Field>
            </>
          )}
          {form.kind === 'add_node' && (
            <>
              <Field label="Name"><input className={inputClass} value={form.name} maxLength={120} onChange={(e) => set({ name: e.target.value })} /></Field>
              <div className="grid grid-cols-2 gap-2">
                <Field label="Category">
                  <select className={inputClass} value={form.category} onChange={(e) => set({ category: e.target.value as Category })}>
                    {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                </Field>
                <Field label="Unit (optional)"><input className={inputClass} value={form.unit} maxLength={20} onChange={(e) => set({ unit: e.target.value })} /></Field>
                <Field label="Capacity"><input type="number" min={0} step="any" className={inputClass} value={form.value} onChange={(e) => set({ value: e.target.value })} /></Field>
                <Field label="Importance 0-1"><input type="number" min={0} max={1} step="0.05" className={inputClass} value={form.importance} onChange={(e) => set({ importance: e.target.value })} /></Field>
              </div>
            </>
          )}
          {form.kind === 'add_edge' && (
            <>
              <Field label="Supplier (supplies…)">{refSelect(form.source, (v) => set({ source: v }))}</Field>
              <Field label="…this node (depends on it)">{refSelect(form.destination, (v) => set({ destination: v }))}</Field>
              <div className="grid grid-cols-2 gap-2">
                <Field label="Type">
                  <select className={inputClass} value={form.relType} onChange={(e) => set({ relType: e.target.value as Relationship })}>
                    {RELATIONSHIPS.map((r) => <option key={r}>{r}</option>)}
                  </select>
                </Field>
                <Field label="Strength 0-1"><input type="number" min={0} max={1} step="0.05" className={inputClass} value={form.strength} onChange={(e) => set({ strength: e.target.value })} /></Field>
              </div>
            </>
          )}
          {form.kind === 'set_edge' && (
            <>
              <Field label="Connection">
                <select className={inputClass} value={form.edge} onChange={(e) => pickEdge(e.target.value)}>
                  <option value="">Choose a connection…</option>
                  {edgeOptions.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
                </select>
              </Field>
              <div className="grid grid-cols-2 gap-2">
                <Field label="New type">
                  <select className={inputClass} value={form.relType} onChange={(e) => set({ relType: e.target.value as Relationship })}>
                    {RELATIONSHIPS.map((r) => <option key={r}>{r}</option>)}
                  </select>
                </Field>
                <Field label="New strength 0-1"><input type="number" min={0} max={1} step="0.05" className={inputClass} value={form.strength} onChange={(e) => set({ strength: e.target.value })} /></Field>
              </div>
            </>
          )}
          <div className="flex gap-2">
            <button className={btnPrimary} disabled={busy} onClick={add}>Add intervention</button>
            <button className={btn} onClick={() => { setOpen(false); setError(null) }}>Cancel</button>
          </div>
        </div>
      ) : (
        <button className={btn} onClick={() => setOpen(true)}>+ Add intervention</button>
      )}
      <p className="text-[11px] text-slate-400">To test restoring a road or a recovery, add a <i>Recovery</i> event instead. Events can only target nodes that already exist.</p>
    </section>
  )
}