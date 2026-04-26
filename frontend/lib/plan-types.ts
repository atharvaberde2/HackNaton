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
  source_excerpt?: string
  source_ref_index?: number | null
  adaptations?: string[]
}

export interface Protocol {
  steps: ProtocolStep[]
  references: ProtocolReference[]
}

export type UnitPriceSource = 'atcc_html' | 'sigma_graphql' | 'thermo_html' | 'llm_estimate' | 'unavailable'
export type ConfidenceLevel = 'HIGH' | 'MEDIUM' | 'LOW'

export interface SupplierQuote {
  supplier: string
  catalog_number: string
  search_url: string
  unit_price_usd: number | null
  unit_price_source: UnitPriceSource
}

export interface MaterialLine {
  name: string
  category: string
  function?: string
  supplier: string
  catalog_number: string
  catalog_unverified: boolean
  supplier_search_url: string
  quantity: string
  unit_price_usd: number
  unit_price_source: UnitPriceSource
  line_total_usd: number
  notes: string
  confidence?: ConfidenceLevel
  confidence_reason?: string
  quotes?: SupplierQuote[]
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

// ─────────── Hypothesis Trace ───────────

export type ClaimAxis =
  | 'mechanism' | 'magnitude' | 'specificity' | 'comparator' | 'operationalization'
export type GradeCertainty = 'high' | 'moderate' | 'low' | 'very_low'
export type EvidenceStance = 'supports' | 'refutes' | 'neutral'

export interface TraceEvidence {
  stance: EvidenceStance
  quote: string
  source_url: string
  source_title?: string
  source_year?: number | null
}

export interface AxisClaim {
  axis: ClaimAxis
  sub_claim: string
  certainty: GradeCertainty
  supports_count: number
  refutes_count: number
  neutral_count: number
  downgrade_reasons: string[]
  top_evidence: TraceEvidence[]
  rationale: string
}

export interface FalsifiabilityResult {
  is_falsifiable: boolean
  threshold_operationalized: boolean
  comparator_realistic: boolean
  outcome_measurable: boolean
  issues: string[]
  suggestion: string
}

export interface EffectSizeBin {
  label: string
  count: number
  examples: string[]
}

export interface EffectSizeHistogram {
  metric: string
  user_predicted_value: number | null
  user_percentile: number | null
  bins: EffectSizeBin[]
  median_reported: number | null
  n_papers: number
  extraction_confidence: 'high' | 'medium' | 'low'
}

export interface HypothesisTrace {
  sub_claims: AxisClaim[]
  weakest_axis: ClaimAxis | null
  weakest_axis_callout: string
  overall_certainty: GradeCertainty
  falsifiability: FalsifiabilityResult
  effect_size: EffectSizeHistogram | null
}

// ─────────── Feasibility ───────────

export type FeasibilityVerdict = 'green' | 'yellow' | 'red' | 'unknown'
export type FeasibilitySource =
  | 'retraction_watch' | 'cellosaurus' | 'atcc_status' | 'addgene' | 'jax'
  | 'antibody_registry' | 'openalex_retraction' | 'other'

export interface FeasibilityFlag {
  verdict: FeasibilityVerdict
  source: FeasibilitySource
  target: string
  message: string
  detail_url: string
  blocking: boolean
}

// ─────────── Synopsis + Compliance ───────────

export interface SynopsisRow {
  label: string
  value: string
}

export interface StudyDesignSynopsis {
  title: string
  rows: SynopsisRow[]
  glp_status: string
  qa_clause: string
  deliverables: string[]
  acceptance_criteria: string[]
}

export type ComplianceStandard = 'MIQE' | 'ARRIVE' | 'MIAME' | 'STAR' | 'general'

export interface ComplianceItem {
  standard: ComplianceStandard
  item: string
  satisfied: boolean
  note: string
}

export interface ComplianceBadge {
  primary_standard: ComplianceStandard
  score: number
  total: number
  items: ComplianceItem[]
  summary: string
}

// ─────────── Workforce ───────────

export interface WorkforceRole {
  role: string
  headcount: number
  fte_hours: number
  responsibilities: string[]
  bottleneck: boolean
}

export interface WorkforcePlan {
  total_fte_hours: number
  total_headcount: number
  roles: WorkforceRole[]
  bottlenecks: string[]
  summary: string
}

// ─────────── Risk register ───────────

export type RiskLikelihood = 'high' | 'medium' | 'low'
export type RiskImpact = 'high' | 'medium' | 'low'

export interface RiskItem {
  title: string
  description: string
  likelihood: RiskLikelihood
  impact: RiskImpact
  mitigation: string
  detection: string
}

export interface RiskRegister {
  items: RiskItem[]
  overall_risk: 'high' | 'medium' | 'low'
  summary: string
}

// ─────────── PhD-style narrative ───────────

export interface NarrativeSection {
  heading: string
  body: string
}

export interface ProposalNarrative {
  title: string
  abstract: string
  sections: NarrativeSection[]
  conclusion: string
}

// ─────────── Claim Tracing Graph ───────────

export type CTGNodeKind = 'root' | 'sub_claim' | 'test' | 'evidence' | 'weak_point' | 'assumption'
export type EvidenceStrength = 'strong_experimental' | 'weak_indirect' | 'theoretical' | 'noise'

export interface CTGNode {
  id: string
  kind: CTGNodeKind
  label: string
  detail: string
  confidence: GradeCertainty
  source_url?: string
  evidence_strength?: EvidenceStrength | null
}

export interface CTGEdge {
  source: string
  target: string
  label: string
  assumption: string
  confidence: GradeCertainty
}

export interface ClaimTracingGraph {
  nodes: CTGNode[]
  edges: CTGEdge[]
}

// ─────────── Scientific method checklist ───────────

export interface MethodChecklistItem {
  section: string
  populated: boolean
  note: string
}

export interface MaterialsSummary {
  high: number
  medium: number
  low: number
  total: number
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
  hypothesis_trace?: HypothesisTrace | null
  feasibility_flags?: FeasibilityFlag[]
  synopsis?: StudyDesignSynopsis | null
  compliance?: ComplianceBadge | null
  workforce?: WorkforcePlan | null
  risk_register?: RiskRegister | null
  narrative?: ProposalNarrative | null
  ctg?: ClaimTracingGraph | null
  method_checklist?: MethodChecklistItem[]
  materials_summary?: MaterialsSummary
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
