import type { ComparisonSummary, ExplainBody, ExplainKind } from '../types'

export const MAX_QUESTION_CHARS = 500

export function formatBytes(n: number | null): string {
  if (n === null) return 'file missing'
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / (1024 * 1024)).toFixed(1)} MB`
}

export const EXPLAIN_KINDS: { kind: Exclude<ExplainKind, 'question'>; label: string }[] = [
  { kind: 'summary', label: 'Summarize this simulation' },
  { kind: 'node', label: 'Why was a node affected?' },
  { kind: 'chains', label: 'Main dependency chains' },
  { kind: 'compare', label: 'Explain a comparison' },
  { kind: 'sensitivity', label: 'Which assumptions look sensitive?' },
  { kind: 'suggestions', label: 'Scenarios to test next' },
  { kind: 'limitations', label: 'Model limitations' },
]

export const MODE_LABEL = { deterministic: 'Built-in rules (no AI)', ai: 'AI-worded, numbers fact-checked' } as const

export interface AskState {
  nodeId: number | null
  comparisonId: number | null
  question: string
  useAi: boolean
}

/** Builds the request for one explanation, or says what is missing. */
export function explainBody(kind: ExplainKind, s: AskState): { body: ExplainBody | null; error: string | null } {
  if (kind === 'node') {
    return s.nodeId === null ? { body: null, error: 'Choose a node first.' }
      : { body: { kind, node_id: s.nodeId, use_ai: s.useAi }, error: null }
  }
  if (kind === 'compare') {
    return s.comparisonId === null ? { body: null, error: 'Choose a comparison that includes this simulation.' }
      : { body: { kind, comparison_id: s.comparisonId, use_ai: s.useAi }, error: null }
  }
  if (kind === 'question') {
    const q = s.question.trim()
    if (q === '') return { body: null, error: 'Type a question.' }
    if (q.length > MAX_QUESTION_CHARS) return { body: null, error: `Keep the question under ${MAX_QUESTION_CHARS} characters.` }
    return { body: { kind, question: q, use_ai: true }, error: null }
  }
  return { body: { kind, use_ai: s.useAi }, error: null }
}

/** Saved comparisons that include this simulation and can still be recomputed. */
export function compatibleComparisons(all: ComparisonSummary[], simId: number): ComparisonSummary[] {
  return all.filter((c) => c.available && c.simulation_ids.includes(simId))
}

export const refLabel = (refs: string[]) => (refs.length ? `[${refs.join(', ')}]` : '')
