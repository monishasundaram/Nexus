import type { Edge, MarkerType, Node } from '@xyflow/react'
import { layoutPositions } from '../results/format'
import type { Category, NodeDiffRow, Snapshot } from '../types'

export type DiffStatus = 'better' | 'worse' | 'same' | 'new'
export type DiffData = { name: string; category: Category; ref: number | null; sel: number | null; status: DiffStatus; added: boolean; dim: boolean }
export type DiffFlowNode = Node<DiffData, 'diff'>

export const DIFF_COLORS = { better: '#22C55E', worse: '#EF4444', same: 'rgba(255,255,255,0.14)', new: '#8B5CF6' } as const
export const EDGE = { base: '#64748B', added: '#8B5CF6', modified: '#F59E0B' } as const

export function statusOf(ref: number | null, sel: number | null): DiffStatus {
  if (ref === null) return 'new'
  if (sel === null) return 'same'
  if (sel - ref > 1e-6) return 'better'
  if (ref - sel > 1e-6) return 'worse'
  return 'same'
}

/** The selected run's graph, coloured by how each node's service level differs from the reference run. */
export function buildDiffGraph(snapshot: Snapshot, rows: NodeDiffRow[], refIdx: number, selIdx: number, dimUnchanged: boolean) {
  const byId = new Map(rows.map((r) => [r.node_id, r]))
  const pos = layoutPositions(snapshot.nodes)
  const nodes: DiffFlowNode[] = []
  for (const n of snapshot.nodes) {
    const row = byId.get(n.id)
    if (!row) continue
    const ref = row.levels[refIdx], sel = row.levels[selIdx]
    const status = statusOf(ref, sel)
    nodes.push({
      id: String(n.id), type: 'diff', position: pos.get(n.id) ?? { x: 0, y: 0 },
      data: { name: n.name, category: n.category, ref, sel, status, added: Boolean(n.added), dim: dimUnchanged && status === 'same' },
    })
  }
  const edges: Edge[] = []
  for (const e of snapshot.edges) {
    if (!byId.has(e.source_id) || !byId.has(e.destination_id)) continue
    const color = e.added ? EDGE.added : e.modified ? EDGE.modified : EDGE.base
    edges.push({
      id: String(e.id), source: String(e.source_id), target: String(e.destination_id),
      markerEnd: { type: 'arrowclosed' as MarkerType, color },
      style: {
        stroke: color, strokeWidth: e.added || e.modified ? 2.5 : 1.2, opacity: e.added || e.modified ? 1 : 0.4,
        strokeDasharray: e.relationship_type === 'partial' ? '6 4' : e.relationship_type === 'backup' ? '2 4' : undefined,
      },
    })
  }
  return { nodes, edges }
}