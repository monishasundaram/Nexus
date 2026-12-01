import { amount, hours, pct, score } from '../results/format'
import type { ReportDoc } from '../types'
import { refLabel } from './helpers'

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
      <h3 className="font-medium">{title}</h3>
      {children}
    </section>
  )
}

export default function ReportView({ report: r }: { report: ReportDoc }) {
  const s = r.summary
  const id = r.identifiers
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold">{r.title}</h2>
        <p className="mt-2 rounded-md border border-warn/40 bg-warn/10 p-2 text-xs text-amber-200">{r.disclaimer}</p>
      </div>

      <Section title="Identifiers">
        <dl className="grid gap-x-6 gap-y-1 text-xs sm:grid-cols-2">
          <div><dt className="inline text-slate-400">Simulation: </dt><dd className="inline">#{id.simulation_id}</dd></div>
          <div><dt className="inline text-slate-400">Scenario: </dt><dd className="inline">{id.scenario_name} v{id.scenario_version} (id {id.scenario_id})</dd></div>
          <div><dt className="inline text-slate-400">Environment: </dt><dd className="inline">{id.environment_name} (id {id.environment_id})</dd></div>
          <div><dt className="inline text-slate-400">Model version: </dt><dd className="inline">{id.model_version}</dd></div>
          <div><dt className="inline text-slate-400">Simulation started: </dt><dd className="inline">{id.simulation_started_at}</dd></div>
          <div><dt className="inline text-slate-400">Baseline fingerprint: </dt><dd className="inline">{id.base_hash ?? '—'}</dd></div>
        </dl>
      </Section>

      <Section title="Where the numbers come from">
        <ul className="space-y-1 text-xs">
          {r.provenance.map((p) => <li key={p.kind}><b className="text-slate-200">{p.kind}.</b> <span className="text-slate-300">{p.text}</span></li>)}
        </ul>
      </Section>

      <Section title="Baseline">
        <p className="text-xs text-slate-300">{r.baseline.description}</p>
        <p className="text-xs text-slate-400">
          Nodes: {Object.entries(r.baseline.nodes_by_category).map(([k, v]) => `${k} ${v}`).join(', ')}. Connections:{' '}
          {Object.entries(r.baseline.edges_by_type).map(([k, v]) => `${k} ${v}`).join(', ')}.
        </p>
        {r.baseline.non_operational_nodes.length > 0 && (
          <p className="text-xs text-amber-200">Not operational at baseline: {r.baseline.non_operational_nodes.map((n) => `${n.name} (${n.state})`).join(', ')}</p>
        )}
      </Section>

      <Section title="Scenario events and assumptions">
        <ul className="list-disc space-y-0.5 pl-5 text-xs text-slate-300">
          {r.events.map((e, i) => (
            <li key={i}>{e.label} · starts at {hours(e.start_time)} · {e.duration === null ? 'lasts the whole run' : `lasts ${hours(e.duration)}`}</li>
          ))}
          {r.modifications.map((m, i) => <li key={`m${i}`}>Intervention: {m}</li>)}
          {r.scenario_assumptions.map((a, i) => <li key={`a${i}`}>Assumption entered by the user: {a}</li>)}
        </ul>
      </Section>

      <Section title="Summary metrics">
        <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
          <div className="rounded-md bg-surface p-2"><div className="text-slate-400">Impact score (index)</div><div className="text-lg font-semibold text-accent">{score(s.impact_score)}</div></div>
          <div className="rounded-md bg-surface p-2"><div className="text-slate-400">Affected nodes</div><div className="text-lg font-semibold">{s.affected_nodes} / {s.total_nodes}</div><div className="text-slate-400">{s.direct_nodes} direct, {s.indirect_nodes} indirect</div></div>
          <div className="rounded-md bg-surface p-2"><div className="text-slate-400">Failed / degraded</div><div className="text-lg font-semibold">{s.failed_nodes} / {s.degraded_nodes}</div></div>
          <div className="rounded-md bg-surface p-2"><div className="text-slate-400">Impact-hours</div><div className="text-lg font-semibold">{amount(s.impact_hours)}</div><div className="text-slate-400">{s.recovered_at === null ? 'no recovery in the run' : `recovered at ${hours(s.recovered_at)}`}</div></div>
        </div>
        {Object.entries(r.unserved).length > 0 && (
          <ul className="text-xs text-slate-300">
            {Object.entries(r.unserved).map(([k, v]) => <li key={k}>Unserved {k}: {amount(v.baseline)} in the baseline, {amount(v.scenario)} in the scenario</li>)}
          </ul>
        )}
      </Section>

      <Section title="Explanation (built-in rules, no AI)">
        {r.explanation.paragraphs.map((p, i) => (
          <p key={i} className="text-xs text-slate-200">{p.text} <span className="text-accent">{refLabel(p.refs)}</span></p>
        ))}
      </Section>

      <Section title={`Affected nodes (${r.affected_nodes.length})`}>
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-135 text-left text-xs">
            <thead className="text-slate-400"><tr><th className="py-1 pr-3">Node</th><th className="pr-3">Category</th><th className="pr-3">Level before</th><th className="pr-3">Level after</th><th className="pr-3">State</th><th className="pr-3">Impact</th></tr></thead>
            <tbody>
              {r.affected_nodes.map((n) => (
                <tr key={n.node_id} className="border-t border-white/5">
                  <td className="py-1 pr-3">{n.name}</td><td className="pr-3">{n.category}</td>
                  <td className="pr-3">{pct(n.baseline_level)}</td><td className="pr-3">{pct(n.level)}</td>
                  <td className="pr-3">{n.baseline_state} → {n.state}</td><td className="pr-3">{n.impact}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section title={`Dependency traces (${r.traces.length})`}>
        <ul tabIndex={0} aria-label="Dependency traces, scrollable" className="max-h-72 space-y-1 overflow-y-auto text-xs text-slate-300">
          {r.traces.map((t) => <li key={t.node_id}>{t.explanation}</li>)}
        </ul>
      </Section>

      <Section title="Scenario comparisons">
        {r.comparisons.length === 0 ? <p className="text-xs text-slate-400">No saved comparison includes this simulation.</p> : r.comparisons.map((c) => (
          <div key={c.id} className="space-y-1 text-xs">
            <p className="text-slate-200">Comparison #{c.id}: {c.simulations.map((x) => x.label).join(' vs ')} (first is the reference)</p>
            <ul className="text-slate-300">{c.metrics.map((m) => <li key={m.label}>{m.label}: {m.values.map((v) => amount(v)).join(' | ')}</li>)}</ul>
            {c.warnings.map((w, i) => <p key={i} className="text-amber-200">Warning: {w}</p>)}
          </div>
        ))}
      </Section>

      <Section title="Sensitivity and uncertainty analyses">
        {r.sensitivity.length === 0 ? <p className="text-xs text-slate-400">No sensitivity or uncertainty analysis exists for this scenario version.</p> : (
          <ul className="space-y-1 text-xs text-slate-300">
            {r.sensitivity.map((a) => <li key={a.id}>{a.kind === 'sweep' ? 'Sweep' : 'Monte Carlo'} #{a.id}: {a.notes[0]}</li>)}
          </ul>
        )}
      </Section>

      {r.warnings.length > 0 && (
        <Section title={`Warnings (${r.warnings.length})`}>
          <ul className="space-y-1 text-xs text-slate-300">{r.warnings.map((w, i) => <li key={i}>[{w.level}] {w.source}: {w.message}</li>)}</ul>
        </Section>
      )}

      <Section title="Methodology, assumptions and limitations">
        <ul className="list-disc space-y-0.5 pl-5 text-xs text-slate-300">{r.methodology.map((m, i) => <li key={i}>{m}</li>)}</ul>
        <p className="text-xs text-slate-400">Impact score formula: {r.formula}</p>
        <details className="text-xs text-slate-300">
          <summary className="cursor-pointer">Assumptions ({r.assumptions.length}) and limitations ({r.limitations.length})</summary>
          <ul className="mt-1 list-disc space-y-0.5 pl-5">
            {r.assumptions.map((a, i) => <li key={`a${i}`}>{a}</li>)}
            {r.limitations.map((l, i) => <li key={`l${i}`}>{l}</li>)}
          </ul>
        </details>
      </Section>
    </div>
  )
}
