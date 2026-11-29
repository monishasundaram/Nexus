export const CATEGORIES = ['building', 'road', 'electricity', 'water', 'drainage',
  'transport', 'communication', 'generic'] as const
export const STATES = ['operational', 'degraded', 'failed', 'maintenance'] as const
export const RELATIONSHIPS = ['required', 'partial', 'backup'] as const

export type Category = (typeof CATEGORIES)[number]
export type State = (typeof STATES)[number]
export type Relationship = (typeof RELATIONSHIPS)[number]

export interface NexusNode {
  id: number
  environment_id: number
  name: string
  category: Category
  description: string
  pos_x: number
  pos_y: number
  state: State
  capacity: number
  demand: number
  importance: number
  latitude: number | null
  longitude: number | null
  meta: Record<string, unknown>
}

export interface NexusEdge {
  id: number
  environment_id: number
  source_id: number
  destination_id: number
  relationship_type: Relationship
  strength: number
  capacity: number | null
  description: string
  meta: Record<string, unknown>
}

export interface EnvironmentSummary {
  id: number
  project_id: number
  name: string
  description: string
  model_version: string
  is_demo: boolean
  created_at: string
  updated_at: string
  node_count: number
  edge_count: number
}

export interface EnvironmentDetail extends EnvironmentSummary {
  nodes: NexusNode[]
  edges: NexusEdge[]
}

export interface ValidationIssue {
  level: 'error' | 'warning' | 'info'
  code: string
  message: string
  node_ids: number[]
  edge_ids: number[]
}

export interface ValidationReport {
  valid: boolean
  error_count: number
  warning_count: number
  issues: ValidationIssue[]
  stats: { node_count: number; edge_count: number; categories: Record<string, number>; has_cycles: boolean }
}

export type EventType =
  | 'failure' | 'capacity_reduction' | 'road_closure'
  | 'resource_shortage' | 'maintenance' | 'recovery'

export interface EventTypeInfo {
  type: EventType
  label: string
  description: string
  param: string | null
  param_label: string | null
  duration: 'optional' | 'required' | 'forbidden'
  targets: Category[] | null
}

export interface ScenarioEvent {
  id: number
  event_type: EventType
  target_node_id: number | null
  params: Record<string, number>
  start_time: number
  duration: number | null
}

export interface Scenario {
  id: number
  environment_id: number
  parent_id: number | null
  name: string
  version: number
  description: string
  status: 'draft' | 'final'
  is_archived: boolean
  assumptions: string[]
  created_at: string
  updated_at: string
  events: ScenarioEvent[]
  simulation_count: number
  environment_name: string
  modifications: Modification[]
  modification_labels: string[]
}

export interface ScenarioIssue {
  level: 'error' | 'warning' | 'info'
  code: string
  message: string
  node_ids: number[]
  event_ids: number[]
}

export interface ScenarioValidationReport {
  valid: boolean
  error_count: number
  warning_count: number
  issues: ScenarioIssue[]
  stats: Record<string, unknown>
}


// ---------- simulations ----------
export interface SimMetrics {
  total_nodes: number
  affected_nodes: number
  direct_nodes: number
  indirect_nodes: number
  failed_nodes: number
  degraded_nodes: number
  improved_nodes: number
  impact_score: number
  peak_time: number
  final_time: number
  final_score: number
  recovered_at: number | null
  impact_hours: number
  affected_categories: Record<string, number>
  score_by_category: Record<string, number>
}

export interface NodeResult {
  node_id: number
  name: string
  category: Category
  importance: number
  baseline_level: number
  level: number
  delta: number
  baseline_state: State
  state: State
  impact: 'direct' | 'indirect' | 'none'
  trend: 'worse' | 'better' | 'same'
  absorbed: boolean
  event_ids: number[]
  availability: number
  output: number
  capacity: number
}

export interface Trace {
  node_id: number
  node_name: string
  impact: 'direct' | 'indirect'
  baseline_level: number
  level: number
  event_ids: number[]
  path: number[]
  path_names: string[]
  edge_ids: number[]
  explanation: string
}

export interface CapacityRow {
  node_id: number
  name: string
  category: string
  unit: string
  nominal_capacity: number
  baseline_output: number
  scenario_output: number
  demand: number
  baseline_unserved: number
  scenario_unserved: number
  baseline_level: number
  scenario_level: number
}

export interface TimelineStep {
  time: number
  impact_score: number
  affected_nodes: number
  failed_nodes: number
  degraded_nodes: number
  active_event_ids: number[]
  starting: number[]
  ending: number[]
}

export interface SimEvent {
  id: number
  type: string
  label: string
  target_node_id: number | null
  params: Record<string, number>
  start_time: number
  duration: number | null
}

export interface SimWarning {
  source: string
  level: 'error' | 'warning' | 'info'
  code: string
  message: string
}

export interface SimResult {
  metrics: SimMetrics
  node_results: NodeResult[]
  traces: Trace[]
  warnings: SimWarning[]
  assumptions: string[]
  limitations: string[]
  capacity: CapacityRow[]
  unserved: Record<string, { baseline: number; scenario: number }>
  timeline: TimelineStep[]
  events: SimEvent[]
  solver: { max_sweeps: number; converged: boolean; steps: number }
  evaluated_at: number
  formula: string
}

export interface SimulationHead {
  id: number
  scenario_id: number
  scenario_name: string
  scenario_version: number
  environment_id: number | null
  environment_name: string
  model_version: string
  status: string
  started_at: string
  completed_at: string | null
  error_summary: string | null
  node_count: number
  edge_count: number
}

export interface SimulationDetail extends SimulationHead {
  result: SimResult | null
}

export interface SimulationRow extends SimulationHead {
  metrics: {
    impact_score: number
    affected_nodes: number
    failed_nodes: number
    degraded_nodes: number
  } | null
}

export interface SnapNode {
  id: number
  name: string
  category: Category
  state: State
  capacity: number
  demand: number
  importance: number
  meta: Record<string, unknown>
  pos_x?: number
  pos_y?: number
  added?: boolean
  modified?: boolean
}

export interface SnapEdge {
  id: number
  source_id: number
  destination_id: number
  relationship_type: Relationship
  strength: number
  capacity: number | null
  added?: boolean
  modified?: boolean
}

export interface Snapshot {
  environment: { id: number; name: string; model_version: string; is_demo?: boolean }
  scenario: { id: number; name: string; version: number; description: string; assumptions: string[] }
  nodes: SnapNode[]
  edges: SnapEdge[]
  events: {
    id: number
    event_type: string
    target_node_id: number | null
    params: Record<string, number>
    start_time: number
    duration: number | null
  }[]
  modifications?: Modification[]
  modification_labels?: string[]
}


// ---------- interventions (modifications on a scenario version) ----------
export type Modification =
  | { type: 'set_capacity'; node_id: number; capacity: number }
  | { type: 'reduce_demand'; node_id: number; reduce_pct: number }
  | { type: 'add_node'; key: string; name: string; category: Category; capacity: number; importance: number; unit: string }
  | { type: 'add_edge'; source: number | string; destination: number | string; relationship_type: Relationship; strength: number }
  | { type: 'set_edge'; edge_id: number; strength?: number; relationship_type?: Relationship }

// ---------- comparisons ----------
export interface CompareSim {
  id: number
  label: string
  scenario_id: number
  scenario_name: string
  scenario_version: number
  environment_id: number
  environment_name: string
  model_version: string
  started_at: string
  evaluated_at: number
  events: string[]
  modifications: string[]
}

export interface MetricRow {
  key: string
  label: string
  values: (number | null)[]
  lower_is_better: boolean
  best: number[]
}

export interface UnservedRow {
  key: string
  baseline: (number | null)[]
  scenario: (number | null)[]
}

export interface CategoryRow {
  category: string
  values: (number | null)[]
}

export interface NodeDiffRow {
  node_id: number
  name: string
  category: Category
  importance: number
  in_all: boolean
  baseline_levels: (number | null)[]
  levels: (number | null)[]
  states: (State | null)[]
  impacts: (string | null)[]
  spread: number
}

export interface Explanation {
  simulation_id: number
  reference_id: number
  headline: string
  details: string[]
}

export interface CompareWarning {
  level: 'warning' | 'info'
  code: string
  message: string
}

export interface Comparison {
  id: number
  created_at: string
  simulations: CompareSim[]
  reference_id: number
  common_node_count: number
  metrics: MetricRow[]
  unserved: UnservedRow[]
  categories: CategoryRow[]
  nodes: NodeDiffRow[]
  explanations: Explanation[]
  warnings: CompareWarning[]
  notes: string[]
}

export interface ComparisonSummary {
  id: number
  created_at: string
  simulation_ids: number[]
  labels: string[]
  available: boolean
}

// ---------- sensitivity and uncertainty analysis (Phase 7) ----------
export type ParamKind = 'capacity' | 'demand_pct' | 'strength' | 'event_duration' | 'event_pct'

export interface ParamCatalog {
  nodes: { id: number; name: string; category: Category; capacity: number; unit: string; has_demand: boolean }[]
  edges: { id: number; label: string; relationship_type: string; strength: number }[]
  events: {
    id: number
    label: string
    event_type: string
    duration: number | null
    can_vary_duration: boolean
    pct: number | null
    can_vary_pct: boolean
  }[]
  kinds: { kind: ParamKind; label: string; target: 'node' | 'edge' | 'event'; hint: string }[]
}

export interface RunMetrics {
  impact_score: number
  affected_nodes: number
  failed_nodes: number
  degraded_nodes: number
  impact_hours: number
  recovered_at: number | null
  peak_time: number
  unserved: Record<string, number>
  baseline_unserved: Record<string, number>
}

export type Trend = 'flat' | 'increasing' | 'decreasing' | 'non-monotone'

export interface SweepPoint {
  value: number
  metrics: RunMetrics
  node_levels: Record<string, number>
}

export interface SweepParamResult {
  kind: ParamKind
  target_id: number
  label: string
  unit: string
  baseline_value: number | null
  points: SweepPoint[]
  summary: {
    score_min: number
    score_max: number
    score_range: number
    affected_range: number
    trend: Trend
    largest_step: { between: [number, number]; score_change: number } | null
  }
}

export interface AnalysisBaseline {
  metrics: RunMetrics
  node_levels: Record<string, number>
}

export interface SweepResult {
  kind: 'sweep'
  runs: number
  baseline: AnalysisBaseline
  parameters: SweepParamResult[]
  ranking: { label: string; kind: ParamKind; target_id: number; score_range: number; affected_range: number; trend: Trend }[]
  notes: string[]
  warnings: SimWarning[]
}

export interface Stats {
  n: number
  mean: number
  std: number
  min: number
  p5: number
  p25: number
  p50: number
  p75: number
  p95: number
  max: number
}

export interface Distribution {
  type: 'uniform' | 'triangular'
  low: number
  high: number
  mode?: number
}

export interface MonteCarloResult {
  kind: 'monte_carlo'
  seed: number
  runs: number
  distributions: {
    kind: ParamKind
    target_id: number
    label: string
    unit: string
    baseline_value: number | null
    distribution: Distribution
  }[]
  baseline: AnalysisBaseline
  stats: {
    impact_score: Stats
    affected_nodes: Stats
    failed_nodes: Stats
    degraded_nodes: Stats
    impact_hours: Stats
    unserved: Record<string, Stats>
    restored: { share: number; stats: Stats | null }
  }
  histogram: { edges: number[]; counts: number[] }
  correlations: { label: string; pearson: number | null }[]
  nodes: { node_id: number; name: string; share_affected: number; share_failed: number; mean_level: number }[]
  samples: { run: number; values: number[]; impact_score: number }[]
  notes: string[]
  warnings: SimWarning[]
}

export interface AnalysisHead {
  id: number
  scenario_id: number
  scenario_name: string | null
  scenario_version: number
  kind: 'sweep' | 'monte_carlo'
  status: 'completed' | 'failed'
  model_version: string
  error_summary: string | null
  created_at: string
  completed_at: string | null
}

export interface AnalysisSummary extends AnalysisHead {
  headline: {
    parameters: number
    runs: number
    top_parameter?: string | null
    top_score_range?: number | null
    seed?: number
    score_mean?: number
    score_p5?: number
    score_p95?: number
  } | null
}

export interface Analysis extends AnalysisHead {
  config: Record<string, unknown>
  result: SweepResult | MonteCarloResult | null
  environment: { id: number; name: string; model_version: string; is_demo: boolean }
  scenario: { id: number; name: string; version: number; description: string; assumptions: string[] }
  nodes: { id: number; name: string; category: Category }[]
}

export interface SweepBody {
  parameters: { kind: ParamKind; target_id: number; values: number[] }[]
}

export interface MonteCarloBody {
  seed: number
  runs: number
  parameters: { kind: ParamKind; target_id: number; distribution: Distribution }[]
}


// ---------- reports and explanations (Phase 8) ----------
export type ReportFormat = 'json' | 'csv' | 'pdf'

export interface ReportRecord {
  id: number
  simulation_id: number
  format: ReportFormat
  created_at: string
  size_bytes: number | null
  available: boolean
  download_url: string
}

export interface ExplainParagraph {
  text: string
  refs: string[]
}

export interface ExplainFact {
  ref: string
  topic: string
  text: string
}

export type ExplainKind =
  | 'summary' | 'node' | 'chains' | 'limitations' | 'sensitivity' | 'suggestions' | 'compare' | 'question'

export interface ExplainRecord {
  id: number
  simulation_id: number
  question: string
  kind: ExplainKind | null
  mode: 'deterministic' | 'ai'
  paragraphs: ExplainParagraph[]
  notes: string[]
  facts: ExplainFact[]
  created_at: string
}

export interface ExplainBody {
  kind: ExplainKind
  node_id?: number
  comparison_id?: number
  question?: string
  use_ai?: boolean
}

export interface ExplainStatus {
  enabled: boolean
  model: string
}

export interface ReportDoc {
  report_version: number
  generated_at: string
  title: string
  disclaimer: string
  provenance: { kind: string; text: string }[]
  identifiers: {
    simulation_id: number
    scenario_id: number
    scenario_name: string
    scenario_version: number
    scenario_description: string
    environment_id: number
    environment_name: string
    is_demo_environment: boolean
    model_version: string
    simulation_started_at: string
    evaluated_at: string
    base_hash: string | null
  }
  baseline: {
    description: string
    nodes_by_category: Record<string, number>
    edges_by_type: Record<string, number>
    non_operational_nodes: { name: string; state: string }[]
  }
  events: { label: string; type: string; start_time: number; duration: number | null; params: Record<string, number> }[]
  modifications: string[]
  scenario_assumptions: string[]
  summary: {
    impact_score: number
    peak_time: number
    final_time: number
    final_score: number
    recovered_at: number | null
    impact_hours: number
    total_nodes: number
    affected_nodes: number
    direct_nodes: number
    indirect_nodes: number
    failed_nodes: number
    degraded_nodes: number
    improved_nodes: number
    affected_categories: string[]
    score_by_category: Record<string, number>
  }
  unserved: Record<string, { baseline: number; scenario: number }>
  node_results: NodeResult[]
  affected_nodes: NodeResult[]
  traces: Trace[]
  capacity: CapacityRow[]
  timeline: TimelineStep[]
  explanation: { kind: string; title: string; mode: string; paragraphs: ExplainParagraph[]; facts: ExplainFact[] }
  comparisons: {
    id: number
    reference_id: number
    simulations: { id: number; label: string }[]
    metrics: { label: string; values: number[] }[]
    explanations: { headline: string; details: string[] }[]
    warnings: string[]
  }[]
  sensitivity: { id: number; kind: 'sweep' | 'monte_carlo'; created_at: string; notes: string[] }[]
  warnings: SimWarning[]
  assumptions: string[]
  limitations: string[]
  formula: string
  methodology: string[]
}
