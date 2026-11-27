import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { Analysis, AnalysisSummary, MonteCarloResult, ParamCatalog, SweepResult } from '../types'
import catalogJson from './fixtures/catalog.json'
import listJson from './fixtures/list.json'
import mcJson from './fixtures/montecarlo.json'
import sweepJson from './fixtures/sweep.json'
import McBuilder from './McBuilder'
import McView from './McView'
import SweepBuilder from './SweepBuilder'
import SweepView from './SweepView'

// Real responses captured from the running backend (NEXUS Campus, "Primary electricity supply failure").
const catalog = catalogJson as unknown as ParamCatalog
const sweep = sweepJson as unknown as Analysis
const mc = mcJson as unknown as Analysis
const list = listJson as unknown as AnalysisSummary[]

const has = (obj: object, keys: string[]) => keys.forEach((k) => expect(obj, `missing "${k}"`).toHaveProperty(k))

describe('API responses match the TypeScript types', () => {
  it('parameter catalog', () => {
    has(catalog, ['nodes', 'edges', 'events', 'kinds'])
    has(catalog.nodes[0], ['id', 'name', 'category', 'capacity', 'unit', 'has_demand'])
    has(catalog.edges[0], ['id', 'label', 'relationship_type', 'strength'])
    has(catalog.events[0], ['id', 'label', 'event_type', 'duration', 'can_vary_duration', 'pct', 'can_vary_pct'])
    has(catalog.kinds[0], ['kind', 'label', 'target', 'hint'])
  })

  it('analysis envelope', () => {
    for (const a of [sweep, mc]) {
      has(a, ['id', 'scenario_id', 'scenario_name', 'scenario_version', 'kind', 'status', 'model_version',
        'error_summary', 'created_at', 'completed_at', 'config', 'result', 'environment', 'scenario', 'nodes'])
      has(a.environment, ['id', 'name', 'model_version', 'is_demo'])
      has(a.scenario, ['id', 'name', 'version', 'description', 'assumptions'])
      has(a.nodes[0], ['id', 'name', 'category'])
    }
    has(list[0], ['id', 'kind', 'status', 'scenario_name', 'headline', 'created_at'])
  })

  it('sweep result', () => {
    const r = sweep.result as SweepResult
    has(r, ['kind', 'runs', 'baseline', 'parameters', 'ranking', 'notes', 'warnings'])
    has(r.baseline.metrics, ['impact_score', 'affected_nodes', 'failed_nodes', 'degraded_nodes', 'impact_hours',
      'recovered_at', 'peak_time', 'unserved', 'baseline_unserved'])
    has(r.parameters[0], ['kind', 'target_id', 'label', 'unit', 'baseline_value', 'points', 'summary'])
    has(r.parameters[0].points[0], ['value', 'metrics', 'node_levels'])
    has(r.parameters[0].summary, ['score_min', 'score_max', 'score_range', 'affected_range', 'trend', 'largest_step'])
    has(r.ranking[0], ['label', 'kind', 'target_id', 'score_range', 'affected_range', 'trend'])
  })

  it('Monte Carlo result', () => {
    const r = mc.result as MonteCarloResult
    has(r, ['kind', 'seed', 'runs', 'distributions', 'baseline', 'stats', 'histogram', 'correlations', 'nodes',
      'samples', 'notes', 'warnings'])
    has(r.distributions[0], ['kind', 'target_id', 'label', 'unit', 'baseline_value', 'distribution'])
    has(r.stats, ['impact_score', 'affected_nodes', 'failed_nodes', 'degraded_nodes', 'impact_hours', 'unserved', 'restored'])
    has(r.stats.impact_score, ['n', 'mean', 'std', 'min', 'p5', 'p25', 'p50', 'p75', 'p95', 'max'])
    has(r.histogram, ['edges', 'counts'])
    has(r.correlations[0], ['label', 'pearson'])
    has(r.nodes[0], ['node_id', 'name', 'share_affected', 'share_failed', 'mean_level'])
    has(r.samples[0], ['run', 'values', 'impact_score'])
  })
})

describe('views render real analysis data', () => {
  it('sweep view shows every parameter, the ranking, the threshold callout and the cautions', () => {
    const html = renderToStaticMarkup(<SweepView result={sweep.result as SweepResult} nodes={sweep.nodes} />)
    expect(html).toContain('Capacity of &#x27;Backup Diesel Generator&#x27;')
    expect(html).toContain('Duration of')
    expect(html).toContain('Which tested range moves the score most?')
    expect(html).toContain('Largest change in impact score')
    expect(html).toContain('Duration does not change the peak impact score')
    expect(html).toContain('not a ranking of real-world importance')
    expect(html).toContain('(current)')
    expect(html).toContain('0.455')                        // the unchanged scenario's impact score
  })

  it('Monte Carlo view labels inputs as assumptions and uses "share of sampled runs"', () => {
    const html = renderToStaticMarkup(<McView result={mc.result as MonteCarloResult} nodes={mc.nodes} />)
    expect(html).toContain('assumptions chosen by the user')
    expect(html).toContain('seed 42')
    expect(html).toContain('share of sampled runs')
    expect(html).toContain('Distribution of the impact score')
    expect(html).toContain('Pearson correlation')
    expect(html).toContain('triangular')
  })

  it('builders start with a valid default request', () => {
    const s = renderToStaticMarkup(<SweepBuilder catalog={catalog} busy={false} onRun={() => undefined} />)
    expect(s).toContain('Run sweep')
    expect(s).toContain('6 engine runs')
    expect(s).not.toContain('Add at least one parameter')
    const m = renderToStaticMarkup(<McBuilder catalog={catalog} busy={false} onRun={() => undefined} />)
    expect(m).toContain('assumptions you choose')
    expect(m).toContain('Run Monte Carlo')
  })
})
