export type NoveltySignal = 'not_found' | 'similar_work_exists' | 'exact_match_found'

export interface ParsedHypothesis {
  intervention: string
  comparator: string
  outcome_metric: string
  threshold: string
  model_system: string
  mechanism: string
  domain: string
}

export interface PlanReference {
  title: string
  url: string
  year: number | null
  source: string
  similarity_note: string
}

export interface LiteratureQC {
  signal: NoveltySignal
  rationale: string
  references: PlanReference[]
}

export interface ProtocolReference {
  source: string
  title: string
  url: string
  doi: string
  snippet: string
}

export interface ProtocolStep {
  step: number
  title: string
  description: string
  duration_minutes: number | null
  critical_parameters: string[]
  grounded_refs: number[]
}

export interface Protocol {
  steps: ProtocolStep[]
  references: ProtocolReference[]
}

export type UnitPriceSource = 'atcc_html' | 'sigma_graphql' | 'thermo_html' | 'llm_estimate' | 'unavailable'

export interface MaterialLine {
  name: string
  category: string
  supplier: string
  catalog_number: string
  catalog_unverified: boolean
  supplier_search_url: string
  quantity: string
  unit_price_usd: number
  unit_price_source: UnitPriceSource
  line_total_usd: number
  notes: string
}

export type RealismSeverity = 'error' | 'warning' | 'info'
export type RealismCategory =
  | 'centrifugation' | 'buffer_chemistry' | 'cell_culture_density'
  | 'cell_culture_timing' | 'missing_control' | 'missing_rrid'
  | 'missing_biosafety' | 'missing_authentication' | 'stat_design' | 'other'

export interface RealismFlag {
  severity: RealismSeverity
  category: RealismCategory
  message: string
  location: string
  suggested_fix: string
  excerpt: string
}

export interface BudgetCategory {
  name: string
  subtotal_usd: number
}

export interface Budget {
  materials_usd: number
  labor_usd: number
  overhead_usd: number
  total_usd: number
  categories: BudgetCategory[]
  assumptions: string[]
}

export interface Phase {
  name: string
  duration_days: number
  depends_on: string[]
  deliverable: string
}

export interface Timeline {
  phases: Phase[]
  total_days: number
  critical_path_days: number
}

export interface ValidationPlan {
  primary_endpoint: string
  success_criteria: string
  failure_criteria: string
  controls: string[]
  statistical_test: string
  sample_size_rationale: string
}

export interface Grounding {
  materials_grounded: number
  materials_total: number
  protocol_refs: number
  protocol_steps_cited: number
  protocol_steps_total: number
}

export interface PricingSummary {
  priced_real: number
  priced_total: number
  by_source: Partial<Record<UnitPriceSource, number>>
}

export interface ExperimentPlan {
  hypothesis: string
  parsed: ParsedHypothesis
  literature_qc: LiteratureQC
  protocol: Protocol
  materials: MaterialLine[]
  budget: Budget
  timeline: Timeline
  validation: ValidationPlan
  latency_ms: number
  warnings: string[]
  grounding: Grounding
  realism_flags: RealismFlag[]
  pricing: PricingSummary
}

export type PlanSection =
  | 'parsed'
  | 'literature_qc'
  | 'protocol'
  | 'materials'
  | 'timeline'
  | 'budget'
  | 'validation'

export interface FeedbackPayload {
  hypothesis: string
  parsed: ParsedHypothesis
  section: PlanSection
  original: string
  correction: string
  rationale?: string
  scientist_id?: string
}
