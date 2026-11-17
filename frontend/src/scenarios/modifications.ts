import type { Category, Modification, Relationship } from '../types'

export type ModKind = Modification['type']

export const MOD_KINDS: { kind: ModKind; label: string; help: string }[] = [
  { kind: 'set_capacity', label: 'Change a node’s capacity', help: 'For example, a bigger backup generator or tank.' },
  { kind: 'reduce_demand', label: 'Reduce a node’s demand', help: 'Lowers what the node requests from its suppliers.' },
  { kind: 'add_node', label: 'Add a node (e.g. a backup supply)', help: 'Then add a connection from it to the nodes it should supply.' },
  { kind: 'add_edge', label: 'Add a connection', help: 'An alternative dependency path or a backup link.' },
  { kind: 'set_edge', label: 'Change a connection', help: 'Change a dependency strength or type.' },
]

export interface ModForm {
  kind: ModKind
  node: string        // existing node id (capacity / demand)
  value: string       // capacity, or reduction in percent
  name: string
  category: Category
  importance: string
  unit: string
  source: string      // 'n:<id>' for an existing node, 'k:<key>' for a node added in this scenario
  destination: string
  relType: Relationship
  strength: string
  edge: string        // existing connection id
}

export const emptyForm = (kind: ModKind = 'set_capacity'): ModForm => ({
  kind, node: '', value: '', name: '', category: 'electricity', importance: '0.5', unit: '',
  source: '', destination: '', relType: 'backup', strength: '1', edge: '',
})

export const refValue = (ref: number | string): string => (typeof ref === 'number' ? `n:${ref}` : `k:${ref}`)

export function parseRef(value: string): number | string {
  return value.startsWith('n:') ? Number(value.slice(2)) : value.slice(2)
}

/** A short, safe key for a new node, unique among the keys already used in this scenario. */
export function slugKey(name: string, taken: string[]): string {
  const base = name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 30) || 'node'
  let key = base
  for (let i = 2; taken.includes(key); i++) key = `${base}_${i}`
  return key
}

function num(text: string, label: string): number {
  const v = Number(text)
  if (text.trim() === '' || !Number.isFinite(v)) throw new Error(`${label} must be a number.`)
  return v
}

/** Turns the form into an API payload. Throws an Error with a readable message if something is missing. */
export function buildModification(f: ModForm, takenKeys: string[]): Modification {
  switch (f.kind) {
    case 'set_capacity': {
      if (!f.node) throw new Error('Choose a node.')
      const capacity = num(f.value, 'Capacity')
      if (capacity < 0) throw new Error('Capacity cannot be negative.')
      return { type: 'set_capacity', node_id: Number(f.node), capacity }
    }
    case 'reduce_demand': {
      if (!f.node) throw new Error('Choose a node.')
      const pct = num(f.value, 'Reduction')
      if (pct <= 0 || pct > 100) throw new Error('Reduction must be above 0 and at most 100 (%).')
      return { type: 'reduce_demand', node_id: Number(f.node), reduce_pct: pct }
    }
    case 'add_node': {
      if (!f.name.trim()) throw new Error('Give the new node a name.')
      const capacity = num(f.value, 'Capacity')
      const importance = num(f.importance, 'Importance')
      if (capacity < 0) throw new Error('Capacity cannot be negative.')
      if (importance < 0 || importance > 1) throw new Error('Importance must be between 0 and 1.')
      return { type: 'add_node', key: slugKey(f.name, takenKeys), name: f.name.trim(), category: f.category, capacity, importance, unit: f.unit.trim() }
    }
    case 'add_edge': {
      if (!f.source || !f.destination) throw new Error('Choose both the supplier and the node it supplies.')
      if (f.source === f.destination) throw new Error('A node cannot depend on itself.')
      const strength = num(f.strength, 'Strength')
      if (strength < 0 || strength > 1) throw new Error('Strength must be between 0 and 1.')
      return { type: 'add_edge', source: parseRef(f.source), destination: parseRef(f.destination), relationship_type: f.relType, strength }
    }
    case 'set_edge': {
      if (!f.edge) throw new Error('Choose a connection.')
      const strength = num(f.strength, 'Strength')
      if (strength < 0 || strength > 1) throw new Error('Strength must be between 0 and 1.')
      return { type: 'set_edge', edge_id: Number(f.edge), strength, relationship_type: f.relType }
    }
  }
}