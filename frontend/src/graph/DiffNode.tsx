import { Handle, Position, type NodeProps } from '@xyflow/react'
import { DIFF_COLORS, type DiffFlowNode } from '../compare/diffGraph'
import { fmtLevel } from '../compare/format'
import { CATEGORY_COLORS } from './style'

export default function DiffNode({ data }: NodeProps<DiffFlowNode>) {
  const changed = data.status === 'better' || data.status === 'worse'
  return (
    <div className="relative w-44 rounded-lg border-2 bg-card py-2 pl-4 pr-3 text-xs shadow-lg transition-opacity"
      style={{ borderColor: DIFF_COLORS[data.status], opacity: data.dim ? 0.2 : 1 }}>
      <span className="absolute left-0 top-0 h-full w-1.5 rounded-l-md" style={{ background: CATEGORY_COLORS[data.category] }} />
      <Handle type="target" position={Position.Left} isConnectable={false} style={{ background: '#22D3EE' }} />
      <div className="flex items-center justify-between gap-1">
        <span className="truncate font-medium text-slate-100">{data.name}</span>
        {data.added && <span className="shrink-0 rounded bg-plasma/30 px-1 text-[10px] text-violet-300">NEW</span>}
      </div>
      <div className="mt-1 text-slate-400">
        {data.status === 'new'
          ? <>only in this run · {fmtLevel(data.sel)}</>
          : <>{fmtLevel(data.ref)} → <span className={changed ? (data.status === 'better' ? 'text-ok' : 'text-red-400') : 'text-slate-200'}>{fmtLevel(data.sel)}</span></>}
      </div>
      <Handle type="source" position={Position.Right} isConnectable={false} style={{ background: '#8B5CF6' }} />
    </div>
  )
}