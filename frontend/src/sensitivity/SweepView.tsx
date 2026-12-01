import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { amount, hours, score } from '../results/format'
import type { Analysis, SweepParamResult, SweepResult } from '../types'
import {
  chartSeries, defaultMetric, levelChanges, metricOptions, metricValue, num3, signed, TREND_TEXT, unservedKeys,
} from './helpers'
import WarningList from './WarningList'

const TOOLTIP = { background: '#111827', border: '1px solid #243049' }

function ParamCard({ param, result, nodes }: { param: SweepParamResult; result: SweepResult; nodes: Analysis['nodes'] }) {
  const [metric, setMetric] = useState(defaultMetric(param.kind))
  const [inspect, setInspect] = useState(0)
  const keys = unservedKeys(param)
  const data = chartSeries(param, metric)
  const xs = [...param.points.map((p) => p.value), ...(param.baseline_value === null ? [] : [param.baseline_value])]
  const lo = Math.min(...xs)
  const hi = Math.max(...xs)
  const step = param.summary.largest_step
  const unit = param.unit && param.unit !== '%' ? ` ${param.unit}` : param.unit
  const point = param.points[Math.min(inspect, param.points.length - 1)]
  const changes = levelChanges(point.node_levels, result.baseline.node_levels, nodes)

  return (
    <section className="space-y-3 rounded-lg border border-white/10 bg-card p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-medium">{param.label}</h3>
          <p className="text-xs text-slate-400">
            Current value: {param.baseline_value === null ? 'the whole run' : `${amount(param.baseline_value)}${unit}`}
            {' · '}Trend: {TREND_TEXT[param.summary.trend]}
          </p>
        </div>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-sm" value={metric}
          aria-label="Metric shown in the chart" onChange={(e) => setMetric(e.target.value)}>
          {metricOptions(keys).map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
        </select>
      </div>

      <div className="h-60">
        <ResponsiveContainer>
          <LineChart data={data} margin={{ top: 22, right: 16, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="#243049" strokeDasharray="3 3" />
            <XAxis type="number" dataKey="x" domain={[lo, hi]} stroke="#94a3b8" fontSize={11}
              label={{ value: `${param.label}${unit ? ` (${unit.trim()})` : ''}`, position: 'insideBottom', offset: -2, fill: '#94a3b8', fontSize: 11 }} />
            <YAxis stroke="#94a3b8" fontSize={11} domain={metric === 'impact_score' ? [0, 1] : ['auto', 'auto']} />
            <Tooltip contentStyle={TOOLTIP} formatter={(v) => (typeof v === 'number' ? num3(v) : '—')} labelFormatter={(x) => `Value ${x}`} />
            {param.baseline_value !== null && (
              <ReferenceLine x={param.baseline_value} stroke="#8B5CF6" strokeDasharray="4 4"
                label={{ value: 'current', fill: '#C4B5FD', fontSize: 11, position: 'top' }} />
            )}
            <Line type="monotone" dataKey="y" stroke="#22D3EE" strokeWidth={2} dot={{ r: 3 }} connectNulls={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="rounded-md border border-white/10 bg-surface p-2 text-xs text-slate-300">
        {step ? (
          <>
            <b>Largest change in impact score</b> between {amount(step.between[0])} and {amount(step.between[1])}{unit}
            {' '}({signed(step.score_change)}). A threshold may lie inside that interval; test more values there to locate it.
          </>
        ) : (
          <>The impact score does not change across the tested values.</>
        )}
        {param.kind === 'event_duration' && param.summary.trend === 'flat' && (
          <> Duration does not change the peak impact score; see impact-hours and recovery time.</>
        )}
      </div>

      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scrollable table">
        <table className="w-full min-w-190 text-left text-xs">
          <thead className="text-slate-400">
            <tr>
              <th className="py-1 pr-3">Value</th><th className="pr-3">Impact score</th><th className="pr-3">Affected</th>
              <th className="pr-3">Failed / degraded</th><th className="pr-3">Impact-hours</th><th className="pr-3">Recovered at</th>
              {keys.map((k) => <th key={k} className="pr-3">Unserved {k}</th>)}
            </tr>
          </thead>
          <tbody>
            {param.points.map((p) => (
              <tr key={p.value} className="border-t border-white/5">
                <td className="py-1 pr-3 font-medium">
                  {amount(p.value)}{p.value === param.baseline_value && <span className="ml-1 text-violet-300">(current)</span>}
                </td>
                <td className="pr-3">{score(p.metrics.impact_score)}</td>
                <td className="pr-3">{p.metrics.affected_nodes}</td>
                <td className="pr-3">{p.metrics.failed_nodes} / {p.metrics.degraded_nodes}</td>
                <td className="pr-3">{num3(p.metrics.impact_hours)}</td>
                <td className="pr-3">{p.metrics.recovered_at === null ? '—' : hours(p.metrics.recovered_at)}</td>
                {keys.map((k) => <td key={k} className="pr-3">{amount(metricValue(p.metrics, `unserved:${k}`) ?? 0)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <details className="text-xs">
        <summary className="cursor-pointer text-slate-300">Which nodes change? (compared with the scenario as it is now)</summary>
        <div className="mt-2 space-y-2">
          <label className="text-slate-400">Tested value{' '}
            <select className="rounded-md border border-white/10 bg-surface px-2 py-1" value={inspect}
              onChange={(e) => setInspect(Number(e.target.value))}>
              {param.points.map((p, i) => <option key={p.value} value={i}>{amount(p.value)}</option>)}
            </select>
          </label>
          {changes.length === 0 ? <p className="text-slate-400">No node’s service level differs from the current scenario.</p> : (
            <ul className="space-y-0.5">
              {changes.map((c) => (
                <li key={c.id}>{c.name}: {num3(c.before)} → {num3(c.after)} <span className="text-slate-400">({signed(c.delta)})</span></li>
              ))}
            </ul>
          )}
        </div>
      </details>
    </section>
  )
}

export default function SweepView({ result, nodes }: { result: SweepResult; nodes: Analysis['nodes'] }) {
  const b = result.baseline.metrics
  const rank = result.ranking.map((r) => ({ name: r.label, range: r.score_range }))
  return (
    <div className="space-y-5">
      <WarningList warnings={result.warnings} />
      <div className="rounded-lg border border-white/10 bg-card p-3 text-sm">
        <b>Scenario as it stands (no parameter changed):</b> impact score {score(b.impact_score)}, {b.affected_nodes} affected nodes,
        {' '}{b.failed_nodes} failed, {b.degraded_nodes} degraded. {result.runs} engine runs in this sweep.
      </div>

      {result.ranking.length > 1 && (
        <section className="space-y-2 rounded-lg border border-white/10 bg-card p-4">
          <h3 className="font-medium">Which tested range moves the score most?</h3>
          <div style={{ height: 40 + rank.length * 38 }}>
            <ResponsiveContainer>
              <BarChart data={rank} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid stroke="#243049" strokeDasharray="3 3" />
                <XAxis type="number" domain={[0, 1]} stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="name" width={190} stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP} formatter={(v) => (typeof v === 'number' ? num3(v) : '—')} />
                <Bar dataKey="range" name="Impact score range" fill="#8B5CF6" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-xs text-slate-400">
            Bars show max minus min impact score inside the ranges <i>you</i> chose. A wider range you chose will look more
            important; this is not a ranking of real-world importance.
          </p>
        </section>
      )}

      {result.parameters.map((p) => <ParamCard key={`${p.kind}:${p.target_id}`} param={p} result={result} nodes={nodes} />)}

      <section>
        <h3 className="mb-1 font-medium">How to read this</h3>
        <ul className="list-disc space-y-1 pl-5 text-xs text-slate-300">{result.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
      </section>
    </div>
  )
}
