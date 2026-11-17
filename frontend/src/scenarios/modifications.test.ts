import { describe, expect, it } from 'vitest'
import { buildModification, emptyForm, parseRef, refValue, slugKey } from './modifications'

const form = (over: Partial<ReturnType<typeof emptyForm>>) => ({ ...emptyForm(), ...over })

describe('slugKey', () => {
  it('makes a safe key', () => {
    expect(slugKey('Solar Array #2!', [])).toBe('solar_array_2')
    expect(slugKey('***', [])).toBe('node')
  })
  it('keeps keys unique', () => {
    expect(slugKey('Solar', ['solar'])).toBe('solar_2')
    expect(slugKey('Solar', ['solar', 'solar_2'])).toBe('solar_3')
  })
  it('stays within the 40 character limit', () => {
    expect(slugKey('x'.repeat(100), []).length).toBeLessThanOrEqual(30)
  })
})

describe('refs', () => {
  it('round-trips existing ids and new-node keys', () => {
    expect(parseRef(refValue(12))).toBe(12)
    expect(parseRef(refValue('solar'))).toBe('solar')
  })
})

describe('buildModification', () => {
  it('builds a capacity change', () => {
    expect(buildModification(form({ kind: 'set_capacity', node: '4', value: '1000' }), [])).toEqual(
      { type: 'set_capacity', node_id: 4, capacity: 1000 })
  })
  it('rejects missing or invalid input with readable messages', () => {
    expect(() => buildModification(form({ kind: 'set_capacity', value: '5' }), [])).toThrow(/Choose a node/)
    expect(() => buildModification(form({ kind: 'set_capacity', node: '4', value: 'abc' }), [])).toThrow(/Capacity must be a number/)
    expect(() => buildModification(form({ kind: 'set_capacity', node: '4', value: '-1' }), [])).toThrow(/negative/)
    expect(() => buildModification(form({ kind: 'reduce_demand', node: '4', value: '0' }), [])).toThrow(/above 0/)
    expect(() => buildModification(form({ kind: 'reduce_demand', node: '4', value: '101' }), [])).toThrow(/at most 100/)
  })
  it('builds a new node with a generated key', () => {
    const m = buildModification(form({ kind: 'add_node', name: ' Solar Array ', value: '500', importance: '0.6', unit: 'kW' }), ['solar_array'])
    expect(m).toEqual({ type: 'add_node', key: 'solar_array_2', name: 'Solar Array', category: 'electricity', capacity: 500, importance: 0.6, unit: 'kW' })
    expect(() => buildModification(form({ kind: 'add_node', value: '5' }), [])).toThrow(/name/)
    expect(() => buildModification(form({ kind: 'add_node', name: 'X', value: '5', importance: '2' }), [])).toThrow(/between 0 and 1/)
  })
  it('builds a connection between an added node and an existing one', () => {
    const m = buildModification(form({ kind: 'add_edge', source: 'k:solar', destination: 'n:3', relType: 'backup', strength: '0.8' }), [])
    expect(m).toEqual({ type: 'add_edge', source: 'solar', destination: 3, relationship_type: 'backup', strength: 0.8 })
    expect(() => buildModification(form({ kind: 'add_edge', source: 'n:3', destination: 'n:3' }), [])).toThrow(/itself/)
    expect(() => buildModification(form({ kind: 'add_edge', source: 'n:3' }), [])).toThrow(/both/)
  })
  it('builds a connection change with both fields', () => {
    expect(buildModification(form({ kind: 'set_edge', edge: '9', relType: 'partial', strength: '0.4' }), [])).toEqual(
      { type: 'set_edge', edge_id: 9, strength: 0.4, relationship_type: 'partial' })
  })
})