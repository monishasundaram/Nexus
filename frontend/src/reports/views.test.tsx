import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { ExplainRecord, NodeResult, ReportDoc } from '../types'
import explainNodeJson from './fixtures/explain_node.json'
import explainSuggestionsJson from './fixtures/explain_suggestions.json'
import nodeResultsJson from './fixtures/node_results.json'
import reportJson from './fixtures/report.json'
import ExplainPanel, { Answer } from './ExplainPanel'
import ReportView from './ReportView'

// Real responses captured from the running backend (NEXUS Campus, "Primary electricity supply failure").
const report = reportJson as unknown as ReportDoc
const nodeAnswer = explainNodeJson as unknown as ExplainRecord
const suggestions = explainSuggestionsJson as unknown as ExplainRecord
const nodes = nodeResultsJson as unknown as NodeResult[]

const has = (obj: object, keys: string[]) => keys.forEach((k) => expect(obj, `missing "${k}"`).toHaveProperty(k))

describe('API responses match the TypeScript types', () => {
  it('report document', () => {
    has(report, ['report_version', 'generated_at', 'title', 'disclaimer', 'provenance', 'identifiers', 'baseline', 'events',
      'modifications', 'scenario_assumptions', 'summary', 'unserved', 'node_results', 'affected_nodes', 'traces', 'capacity',
      'timeline', 'explanation', 'comparisons', 'sensitivity', 'warnings', 'assumptions', 'limitations', 'formula', 'methodology'])
    has(report.identifiers, ['simulation_id', 'scenario_id', 'scenario_name', 'scenario_version', 'scenario_description',
      'environment_id', 'environment_name', 'is_demo_environment', 'model_version', 'simulation_started_at', 'evaluated_at', 'base_hash'])
    has(report.baseline, ['description', 'nodes_by_category', 'edges_by_type', 'non_operational_nodes'])
    has(report.summary, ['impact_score', 'peak_time', 'final_time', 'final_score', 'recovered_at', 'impact_hours', 'total_nodes',
      'affected_nodes', 'direct_nodes', 'indirect_nodes', 'failed_nodes', 'degraded_nodes', 'improved_nodes', 'affected_categories', 'score_by_category'])
    has(report.events[0], ['label', 'type', 'start_time', 'duration', 'params'])
    has(report.explanation, ['kind', 'title', 'mode', 'paragraphs', 'facts'])
    has(report.comparisons[0], ['id', 'reference_id', 'simulations', 'metrics', 'explanations', 'warnings'])
    has(report.sensitivity[0], ['id', 'kind', 'created_at', 'notes'])
  })

  it('explanations', () => {
    for (const e of [nodeAnswer, suggestions]) {
      has(e, ['id', 'simulation_id', 'question', 'kind', 'mode', 'paragraphs', 'notes', 'facts', 'created_at'])
      has(e.paragraphs[0], ['text', 'refs'])
      has(e.facts[0], ['ref', 'topic', 'text'])
    }
  })
})

describe('views render real data', () => {
  it('the report shows identifiers, provenance, numbers, comparison, sensitivity and the disclaimer', () => {
    const html = renderToStaticMarkup(<ReportView report={report} />)
    expect(html).toContain('NEXUS simulation report: Primary electricity supply failure v1')
    expect(html).toContain('Educational what-if simulation')
    expect(html).toContain('Where the numbers come from')
    expect(html).toContain('AI-generated text')
    expect(html).toContain('0.455')
    expect(html).toContain('14 / 21')
    expect(html).toContain('Unserved electricity (kW): 0 in the baseline, 470 in the scenario')
    expect(html).toContain('Comparison #1')
    expect(html).toContain('Sweep #')
    expect(html).toContain('Affected nodes (14)')
    expect(html).toContain('Main Substation')
  })

  it('an answer shows its mode, its text, its citations and the facts behind them', () => {
    const html = renderToStaticMarkup(<Answer rec={nodeAnswer} />)
    expect(html).toContain("Why was &#x27;Main Substation&#x27; affected?")
    expect(html).toContain('Built-in rules (no AI)')
    expect(html).toContain('100% -&gt; 41%')
    expect(html).toContain('Facts used')
    expect(html).toMatch(/\[F\d+/)
  })

  it('an AI answer is labelled as such and rejection notes are shown', () => {
    const ai: ExplainRecord = { ...suggestions, mode: 'ai', notes: ['The AI answer was rejected because it cited no facts. The built-in explanation is shown instead.'] }
    const html = renderToStaticMarkup(<Answer rec={ai} />)
    expect(html).toContain('AI-worded, numbers fact-checked')
    expect(html).toContain('was rejected')
  })

  it('suggestions are labelled as ideas to test, not predictions', () => {
    const html = renderToStaticMarkup(<Answer rec={suggestions} />)
    expect(html).toContain('not predictions')
    expect(html).toContain('Idea to test')
  })

  it('the panel offers every built-in question and starts without any AI controls', () => {
    const html = renderToStaticMarkup(<ExplainPanel simId={1} nodes={nodes} />)
    for (const label of ['Summarize this simulation', 'Why was a node affected?', 'Main dependency chains', 'Explain a comparison',
      'Which assumptions look sensitive?', 'Scenarios to test next', 'Model limitations'])
      expect(html).toContain(label)
    expect(html).toContain('not a probability')
    expect(html).not.toContain('Ask AI')                                // shown only when the server reports an AI key
  })
})
