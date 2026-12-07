import { Handle, Position, type NodeProps } from '@xyflow/react'
import { pct } from '../results/format'
import type { ResultFlowNode } from '../results/graphData'
import { CATEGORY_COLORS, STATE_COLORS } from './style'

export default function ResultNode({ data }: NodeProps<ResultFlowNode>) {
  const r = data.result
  const ring = data.mark === 'selected' ? '#EBA574' : data.mark === 'path' ? '#B8A4F5'
    : r.impact === 'direct' ? '#F5F0E8' : 'rgba(255,255,255,0.14)'
  return (
    <div
      className="relative w-44 rounded-lg border-2 bg-card py-2 pl-4 pr-3 text-xs shadow-lg transition-opacity"
      style={{ borderColor: ring, opacity: data.dim ? 0.2 : 1 }}
    >
      <span className="absolute left-0 top-0 h-full w-1.5 rounded-l-md" style={{ background: CATEGORY_COLORS[r.category] }} />
      <Handle type="target" position={Position.Left} isConnectable={false} style={{ background: '#EBA574' }} />
      <div className="flex items-center justify-between gap-1">
        <span className="truncate font-medium text-slate-100">{r.name}</span>
        {data.snap.added && <span className="shrink-0 rounded bg-plasma/30 px-1 text-[10px] text-sky-300">NEW</span>}
      </div>
      <div className="mt-1 flex items-center gap-1.5 text-slate-400">
        <span className="h-2 w-2 rounded-full" style={{ background: STATE_COLORS[r.state] }} />
        <span className="capitalize">{r.state}</span>
        <span>·</span>
        <span className="text-slate-200">{pct(r.level)}</span>
      </div>
      {r.trend !== 'same' && (
        <div className="mt-0.5 text-[10px] uppercase tracking-wide text-slate-400">
          {r.impact === 'none' ? (r.trend === 'better' ? 'improved' : '') : r.impact}
          {r.baseline_level !== r.level && ` · was ${pct(r.baseline_level)}`}
        </div>
      )}
      <Handle type="source" position={Position.Right} isConnectable={false} style={{ background: '#B8A4F5' }} />
    </div>
  )
}