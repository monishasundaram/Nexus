import '@xyflow/react/dist/style.css'
import { useMemo } from 'react'
import { Background, Controls, MiniMap, ReactFlow } from '@xyflow/react'
import { buildDiffGraph, DIFF_COLORS } from '../compare/diffGraph'
import { diffNodeTypes } from '../graph/diffNodeTypes'
import type { NodeDiffRow, Snapshot } from '../types'

interface Props {
  snapshot: Snapshot
  rows: NodeDiffRow[]
  refIdx: number
  selIdx: number
  dimUnchanged: boolean
}

export default function DiffGraph({ snapshot, rows, refIdx, selIdx, dimUnchanged }: Props) {
  const graph = useMemo(() => buildDiffGraph(snapshot, rows, refIdx, selIdx, dimUnchanged),
    [snapshot, rows, refIdx, selIdx, dimUnchanged])
  return (
    <ReactFlow nodes={graph.nodes} edges={graph.edges} nodeTypes={diffNodeTypes} nodesDraggable={false}
      nodesConnectable={false} elementsSelectable={false} colorMode="dark" minZoom={0.1} fitView>
      <Background gap={24} color="#2F383F" />
      <Controls showInteractive={false} />
      <MiniMap pannable zoomable maskColor="rgba(13,15,16,0.7)" style={{ background: '#14181B' }}
        nodeColor={(n) => DIFF_COLORS[(n.data as { status: keyof typeof DIFF_COLORS }).status]} />
    </ReactFlow>
  )
}