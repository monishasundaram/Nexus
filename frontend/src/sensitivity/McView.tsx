import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { amount, pct, score } from '../results/format'
import type { Analysis, MonteCarloResult, Stats } from '../types'
import { histogramRows, num3 } from './helpers'
import WarningList from './WarningList'

const TOOLTIP = { background: '#FFFFFF', border: '1px solid #E1DBCF' }
const COLS: (keyof Stats)[] = ['mean', 'std', 'min', 'p5', 'p25', 'p50', 'p75', 'p95', 'max']

function StatRow({ label, s }: { label: string; s: Stats }) {
  return (
    <tr className="border-t border-white/5">
      <td className="py-1 pr-3 font-medium">{label}</td>
      {COLS.map((c) => <td key={c} className="pr-3 tabular-nums">{num3(s[c])}</td>)}
    </tr>
  )
}

export default function McView({ result, nodes }: { result: MonteCarloResult; nodes: Analysis['nodes'] }) {
  const st = result.stats
  const hist = histogramRows(result.histogram)
  const corr = result.correlations.map((c) => ({ name: c.label, value: c.pearson ?? 0, na: c.pearson === null }))
  const levelOf = new Map(nodes.map((n) => [n.id, n.category]))

  return (
    <div className="space-y-5">
      <div className="rounded-md border border-warn/40 bg-warn/10 p-3 text-xs text-amber-200">
        The input ranges below are <b>assumptions chosen by the user</b>, not measured or empirically established
        probabilities. Every statistic describes the {result.runs} sampled runs of this model only.
      </div>
      <WarningList warnings={result.warnings} />

      <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
        <h3 className="font-medium">Inputs used (seed {result.seed}, {result.runs} runs)</h3>
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-135 text-left text-xs">
            <thead className="text-slate-400">
              <tr><th className="py-1 pr-3">Parameter</th><th className="pr-3">Distribution</th><th className="pr-3">Low</th>
                <th className="pr-3">Mode</th><th className="pr-3">High</th><th className="pr-3">Current</th></tr>
            </thead>
            <tbody>
              {result.distributions.map((d) => (
                <tr key={`${d.kind}:${d.target_id}`} className="border-t border-white/5">
                  <td className="py-1 pr-3">{d.label}</td><td className="pr-3">{d.distribution.type}</td>
                  <td className="pr-3">{amount(d.distribution.low)}</td>
                  <td className="pr-3">{d.distribution.mode === undefined ? '—' : amount(d.distribution.mode)}</td>
                  <td className="pr-3">{amount(d.distribution.high)}</td>
                  <td className="pr-3">{d.baseline_value === null ? 'whole run' : amount(d.baseline_value)}{d.unit && d.baseline_value !== null ? ` ${d.unit}` : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
        <h3 className="font-medium">Statistics over the sampled runs</h3>
        <p className="text-xs text-slate-400">
          Scenario as it stands: impact score {score(result.baseline.metrics.impact_score)}. p5 and p95 are the 5th and 95th
          percentiles of the sampled values.
        </p>
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-190 text-left text-xs">
            <thead className="text-slate-400">
              <tr><th className="py-1 pr-3">Output</th>{COLS.map((c) => <th key={c} className="pr-3">{c}</th>)}</tr>
            </thead>
            <tbody>
              <StatRow label="Impact score (index)" s={st.impact_score} />
              <StatRow label="Affected nodes" s={st.affected_nodes} />
              <StatRow label="Failed nodes" s={st.failed_nodes} />
              <StatRow label="Degraded nodes" s={st.degraded_nodes} />
              <StatRow label="Impact-hours" s={st.impact_hours} />
              {Object.entries(st.unserved).map(([k, s]) => <StatRow key={k} label={`Unserved ${k}`} s={s} />)}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-400">
          Share of sampled runs in which service was fully restored before the end: {pct(st.restored.share)}
          {st.restored.stats && <> (recovery time, median {num3(st.restored.stats.p50)} h)</>}.
        </p>
      </section>

      <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
        <h3 className="font-medium">Distribution of the impact score</h3>
        <div className="h-56">
          <ResponsiveContainer>
            <BarChart data={hist} margin={{ top: 8, right: 16, bottom: 28, left: 0 }}>
              <CartesianGrid stroke="#E1DBCF" strokeDasharray="3 3" />
              <XAxis dataKey="label" stroke="#78716C" fontSize={10} interval={0} angle={-30} textAnchor="end" height={50} />
              <YAxis allowDecimals={false} stroke="#78716C" fontSize={11} />
              <Tooltip contentStyle={TOOLTIP} formatter={(v) => [`${v} of ${result.runs} runs`, 'Count']} />
              <Bar dataKey="count" fill="#0F766E" isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-slate-400">Number of sampled runs per impact-score interval.</p>
      </section>

      <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
        <h3 className="font-medium">Which sampled input moves the score?</h3>
        <div style={{ height: 40 + corr.length * 38 }}>
          <ResponsiveContainer>
            <BarChart data={corr} layout="vertical" margin={{ left: 8, right: 16 }}>
              <CartesianGrid stroke="#E1DBCF" strokeDasharray="3 3" />
              <XAxis type="number" domain={[-1, 1]} stroke="#78716C" fontSize={11} />
              <YAxis type="category" dataKey="name" width={190} stroke="#78716C" fontSize={11} />
              <Tooltip contentStyle={TOOLTIP} formatter={(v) => (typeof v === 'number' ? num3(v) : '—')} />
              <Bar dataKey="value" name="Correlation" isAnimationActive={false}>
                {corr.map((c) => <Cell key={c.name} fill={c.value < 0 ? '#16A34A' : '#DC2626'} fillOpacity={c.na ? 0.15 : 1} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-slate-400">
          Pearson correlation between each sampled input and the impact score across the runs (−1 to 1). It describes
          association inside this model and these ranges only.
          {result.correlations.some((c) => c.pearson === null) && ' A faint bar means the input or the score did not vary, so no correlation exists.'}
        </p>
      </section>

      <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
        <h3 className="font-medium">Nodes most often worse off (share of sampled runs)</h3>
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-135 text-left text-xs">
            <thead className="text-slate-400">
              <tr><th className="py-1 pr-3">Node</th><th className="pr-3">Category</th><th className="pr-3">Affected</th>
                <th className="pr-3">Failed</th><th className="pr-3">Mean service level</th></tr>
            </thead>
            <tbody>
              {result.nodes.map((n) => (
                <tr key={n.node_id} className="border-t border-white/5">
                  <td className="py-1 pr-3">{n.name}</td><td className="pr-3">{levelOf.get(n.node_id) ?? '—'}</td>
                  <td className="pr-3">{pct(n.share_affected)}</td><td className="pr-3">{pct(n.share_failed)}</td>
                  <td className="pr-3">{num3(n.mean_level)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-400">Shows up to 30 nodes. “Affected” means the node’s service level is lower than in the baseline.</p>
      </section>

      <details className="rounded-lg border border-white/10 bg-card p-4 text-xs">
        <summary className="cursor-pointer font-medium text-slate-200">Every sampled run (first 100)</summary>
        <div className="mt-2 overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
          <table className="w-full min-w-135 text-left">
            <thead className="text-slate-400">
              <tr><th className="py-1 pr-3">Run</th>
                {result.distributions.map((d) => <th key={`${d.kind}:${d.target_id}`} className="pr-3">{d.label}</th>)}
                <th className="pr-3">Impact score</th></tr>
            </thead>
            <tbody>
              {result.samples.slice(0, 100).map((s) => (
                <tr key={s.run} className="border-t border-white/5">
                  <td className="py-1 pr-3">{s.run}</td>
                  {s.values.map((v, i) => <td key={i} className="pr-3 tabular-nums">{num3(v)}</td>)}
                  <td className="pr-3 tabular-nums">{score(s.impact_score)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>

      <section>
        <h3 className="mb-1 font-medium">How to read this</h3>
        <ul className="list-disc space-y-1 pl-5 text-xs text-slate-300">{result.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
      </section>
    </div>
  )
}
