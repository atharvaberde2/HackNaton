"""Schemas for the experiment-planning pipeline (separate from the legacy
fact-checking schemas in schemas.py)."""
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, Optional
from enum import Enum


class _Base(BaseModel):
    # `model_system` triggers Pydantic's `model_` protected-namespace warning;
    # we have no Pydantic v1 model fields to clash with, so silence it globally.
    model_config = ConfigDict(protected_namespaces=())


class NoveltySignal(str, Enum):
    NOT_FOUND = "not_found"
    SIMILAR_EXISTS = "similar_work_exists"
    EXACT_MATCH = "exact_match_found"


class ParsedHypothesis(_Base):
    intervention: str = Field(..., description="What is being changed or applied")
    comparator: str = Field(..., description="The control or baseline being compared against")
    outcome_metric: str = Field(..., description="What is measured")
    threshold: str = Field(..., description="The numeric/categorical success threshold")
    model_system: str = Field(..., description="Cells, mice, samples, etc.")
    mechanism: str = Field(..., description="Hypothesized biological/chemical mechanism")
    domain: str = Field(..., description="Diagnostics, cell biology, microbiology, climate, etc.")


class Reference(BaseModel):
    title: str
    url: str
    year: Optional[int] = None
    source: str = ""  # openalex / semantic_scholar / pubmed
    similarity_note: str = ""


class LiteratureQC(BaseModel):
    signal: NoveltySignal
    rationale: str
    references: list[Reference]


class ProtocolReference(BaseModel):
    source: str  # protocols.io / bio-protocol / nature_protocols / JoVE / OpenWetWare / other
    title: str
    url: str
    doi: str = ""
    snippet: str = ""


class ProtocolStep(BaseModel):
    step: int
    title: str
    description: str
    duration_minutes: Optional[int] = None
    critical_parameters: list[str] = []
    grounded_refs: list[int] = []  # indices into Protocol.references (1-based)
    source_excerpt: str = ""        # verbatim methodology paragraph the step adapts
    source_ref_index: Optional[int] = None  # 1-based index into Protocol.references for the excerpt
    adaptations: list[str] = []     # explicit list of parameter changes vs. the source


class Protocol(BaseModel):
    steps: list[ProtocolStep]
    references: list[ProtocolReference]


UnitPriceSource = Literal["atcc_html", "sigma_graphql", "thermo_html", "llm_estimate", "unavailable"]
ConfidenceLevel = Literal["HIGH", "MEDIUM", "LOW"]


class SupplierQuote(_Base):
    supplier: str
    catalog_number: str = ""
    search_url: str
    unit_price_usd: Optional[float] = None
    unit_price_source: UnitPriceSource = "llm_estimate"


class MaterialLine(BaseModel):
    name: str
    category: Literal["reagent", "consumable", "equipment", "kit", "cell_line", "organism", "service"]
    function: str = ""                  # role in the experiment (1-line)
    supplier: str
    catalog_number: str
    catalog_unverified: bool = True
    supplier_search_url: str = ""
    quantity: str
    unit_price_usd: float
    unit_price_source: UnitPriceSource = "llm_estimate"
    line_total_usd: float
    notes: str = ""
    confidence: ConfidenceLevel = "LOW"
    confidence_reason: str = ""         # deterministic rule that produced the rating
    quotes: list[SupplierQuote] = []    # cross-supplier price quotes (best-effort)


class BudgetCategory(BaseModel):
    name: str
    subtotal_usd: float


class Budget(BaseModel):
    materials_usd: float
    labor_usd: float
    overhead_usd: float
    total_usd: float
    categories: list[BudgetCategory]
    assumptions: list[str]


class Phase(BaseModel):
    name: str
    duration_days: int
    depends_on: list[str] = []
    deliverable: str


class Timeline(BaseModel):
    phases: list[Phase]
    total_days: int
    critical_path_days: int


class ValidationPlan(BaseModel):
    primary_endpoint: str
    success_criteria: str
    failure_criteria: str
    controls: list[str]
    statistical_test: str
    sample_size_rationale: str


RealismSeverity = Literal["error", "warning", "info"]
RealismCategory = Literal[
    "centrifugation", "buffer_chemistry", "cell_culture_density",
    "cell_culture_timing", "missing_control", "missing_rrid",
    "missing_biosafety", "missing_authentication", "stat_design", "other",
]


class RealismFlag(_Base):
    severity: RealismSeverity
    category: RealismCategory
    message: str                    # human-readable: "Centrifuge speed given as RPM without × g or rotor"
    location: str = ""              # e.g. "protocol step 3" or "validation: sample_size_rationale"
    suggested_fix: str = ""         # e.g. "Specify '300 × g, 5 min, 4 °C, swinging-bucket rotor'"
    excerpt: str = ""               # the offending substring


class PlanRequest(BaseModel):
    hypothesis: str


class FeedbackRequest(_Base):
    hypothesis: str
    parsed: ParsedHypothesis
    section: Literal["parsed", "literature_qc", "protocol", "materials",
                     "timeline", "budget", "validation"]
    original: str
    correction: str
    rationale: str = ""
    scientist_id: str = "anon"


class FeedbackEntry(_Base):
    id: int
    ts: float
    hypothesis: str
    domain: str
    section: str
    original: str
    correction: str
    rationale: str


# ─────────── Hypothesis Trace (5-axis claim decomposition) ───────────

ClaimAxis = Literal["mechanism", "magnitude", "specificity", "comparator", "operationalization"]
GradeCertainty = Literal["high", "moderate", "low", "very_low"]
EvidenceStance = Literal["supports", "refutes", "neutral"]


class TraceEvidence(_Base):
    stance: EvidenceStance
    quote: str                       # the verbatim sentence we lifted
    source_url: str
    source_title: str = ""
    source_year: Optional[int] = None


class AxisClaim(_Base):
    axis: ClaimAxis
    sub_claim: str                   # the falsifiable sub-claim text
    certainty: GradeCertainty
    supports_count: int = 0
    refutes_count: int = 0
    neutral_count: int = 0
    downgrade_reasons: list[str] = []   # plain-English GRADE-style reasons
    top_evidence: list[TraceEvidence] = []
    rationale: str = ""              # one-sentence why this certainty


class FalsifiabilityResult(_Base):
    is_falsifiable: bool
    threshold_operationalized: bool
    comparator_realistic: bool
    outcome_measurable: bool
    issues: list[str] = []
    suggestion: str = ""


class EffectSizeBin(_Base):
    label: str                       # e.g. "5–10pp"
    count: int                       # number of papers reporting an effect in this bin
    examples: list[str] = []         # short citation strings


class EffectSizeHistogram(_Base):
    metric: str                      # e.g. "post-thaw viability gain (pp)"
    user_predicted_value: Optional[float] = None
    user_percentile: Optional[float] = None    # 0-100, where the prediction sits
    bins: list[EffectSizeBin] = []
    median_reported: Optional[float] = None
    n_papers: int = 0
    extraction_confidence: Literal["high", "medium", "low"] = "medium"


class HypothesisTrace(_Base):
    sub_claims: list[AxisClaim] = []
    weakest_axis: Optional[ClaimAxis] = None
    weakest_axis_callout: str = ""        # one-line top-line summary
    overall_certainty: GradeCertainty = "low"
    falsifiability: FalsifiabilityResult
    effect_size: Optional[EffectSizeHistogram] = None


# ─────────── Feasibility Checks (parallel to Lit QC) ───────────

FeasibilityVerdict = Literal["green", "yellow", "red", "unknown"]
FeasibilitySource = Literal[
    "retraction_watch", "cellosaurus", "atcc_status", "addgene", "jax",
    "antibody_registry", "openalex_retraction", "other",
]


class FeasibilityFlag(_Base):
    verdict: FeasibilityVerdict
    source: FeasibilitySource
    target: str                      # what we checked (e.g. "HeLa CCL-2", "DOI:10.xxx")
    message: str                     # human-readable verdict
    detail_url: str = ""             # link to the authoritative record
    blocking: bool = False           # True if this should hard-block the experiment


# ─────────── Study Design Synopsis (Page-1 PI-readable table) ───────────

class SynopsisRow(_Base):
    label: str        # "Test system" / "Group sizes" / "Route" / "Endpoints" / "Sacrifice" / "Deliverables"
    value: str


class StudyDesignSynopsis(_Base):
    title: str = ""
    rows: list[SynopsisRow] = []
    glp_status: str = "non-GLP, exploratory"
    qa_clause: str = ""
    deliverables: list[str] = []
    acceptance_criteria: list[str] = []


# ─────────── MIQE / ARRIVE / MIAME compliance ───────────

ComplianceStandard = Literal["MIQE", "ARRIVE", "MIAME", "STAR", "general"]


class ComplianceItem(_Base):
    standard: ComplianceStandard
    item: str                       # e.g. "Reverse transcription details documented"
    satisfied: bool
    note: str = ""


class ComplianceBadge(_Base):
    primary_standard: ComplianceStandard
    score: int = 0                  # 0..100 satisfied items
    total: int = 0
    items: list[ComplianceItem] = []
    summary: str = ""


# ─────────── Workforce / personnel ───────────

class WorkforceRole(_Base):
    role: str                          # "PhD researcher", "Lab technician", "Instrumentation specialist", ...
    headcount: int                     # n required for the duration
    fte_hours: float                   # total hours of THIS role across the project
    responsibilities: list[str] = []   # 2–4 short bullets
    bottleneck: bool = False           # is this role on the critical path?


class WorkforcePlan(_Base):
    total_fte_hours: float = 0
    total_headcount: int = 0
    roles: list[WorkforceRole] = []
    bottlenecks: list[str] = []        # plain-english bottleneck callouts
    summary: str = ""                  # one paragraph the PI can drop into a proposal


# ─────────── Risk register ───────────

RiskLikelihood = Literal["high", "medium", "low"]
RiskImpact = Literal["high", "medium", "low"]


class RiskItem(_Base):
    title: str
    description: str
    likelihood: RiskLikelihood
    impact: RiskImpact
    mitigation: str
    detection: str = ""                # how the team will know this risk has materialised


class RiskRegister(_Base):
    items: list[RiskItem] = []
    overall_risk: Literal["high", "medium", "low"] = "medium"
    summary: str = ""


# ─────────── PhD-style narrative ───────────

class NarrativeSection(_Base):
    heading: str                        # "Background", "Hypothesis", "Approach", ...
    body: str                           # 1–4 paragraphs of prose


class ProposalNarrative(_Base):
    title: str = ""
    abstract: str = ""                  # ≤ 250 words executive summary
    sections: list[NarrativeSection] = []
    conclusion: str = ""                # what success looks like + why this advances the field


# ─────────── Claim Tracing Graph (visual structure) ───────────

CTGNodeKind = Literal["root", "sub_claim", "test", "evidence", "weak_point", "assumption"]
EvidenceStrength = Literal["strong_experimental", "weak_indirect", "theoretical", "noise"]


class CTGNode(_Base):
    id: str
    kind: CTGNodeKind
    label: str                          # short title
    detail: str = ""                    # 1–3 sentences shown on click
    confidence: GradeCertainty = "moderate"
    source_url: str = ""                # if kind == 'evidence'
    evidence_strength: Optional[EvidenceStrength] = None


class CTGEdge(_Base):
    source: str                         # source node id
    target: str                         # target node id
    label: str = ""                     # 1-line "why this connection exists"
    assumption: str = ""                # the load-bearing assumption
    confidence: GradeCertainty = "moderate"


class ClaimTracingGraph(_Base):
    nodes: list[CTGNode] = []
    edges: list[CTGEdge] = []


# ─────────── Scientific method checklist ───────────

class MethodChecklistItem(_Base):
    section: str                        # "Hypothesis", "Lit validation", "CTG", "Materials", ...
    populated: bool                     # is this section filled in this plan?
    note: str = ""                      # what the user can verify here


class ExperimentPlan(BaseModel):
    hypothesis: str
    parsed: ParsedHypothesis
    literature_qc: LiteratureQC
    protocol: Protocol
    materials: list[MaterialLine]
    budget: Budget
    timeline: Timeline
    validation: ValidationPlan
    latency_ms: int
    warnings: list[str] = []
    grounding: dict = {}  # counts: {materials_grounded, materials_total, protocol_refs}
    realism_flags: list[RealismFlag] = []
    pricing: dict = {}    # counts: {priced_real, priced_total, by_source: {atcc_html: N, ...}}
    hypothesis_trace: Optional[HypothesisTrace] = None
    feasibility_flags: list[FeasibilityFlag] = []
    synopsis: Optional[StudyDesignSynopsis] = None
    compliance: Optional[ComplianceBadge] = None
    workforce: Optional[WorkforcePlan] = None
    risk_register: Optional[RiskRegister] = None
    narrative: Optional[ProposalNarrative] = None
    ctg: Optional[ClaimTracingGraph] = None
    method_checklist: list[MethodChecklistItem] = []
    materials_summary: dict = {}        # {high: N, medium: N, low: N, total: N}
