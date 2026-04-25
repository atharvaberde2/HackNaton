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


class Protocol(BaseModel):
    steps: list[ProtocolStep]
    references: list[ProtocolReference]


UnitPriceSource = Literal["atcc_html", "sigma_graphql", "thermo_html", "llm_estimate", "unavailable"]


class MaterialLine(BaseModel):
    name: str
    category: Literal["reagent", "consumable", "equipment", "kit", "cell_line", "organism", "service"]
    supplier: str
    catalog_number: str
    catalog_unverified: bool = True
    supplier_search_url: str = ""
    quantity: str
    unit_price_usd: float
    unit_price_source: UnitPriceSource = "llm_estimate"
    line_total_usd: float
    notes: str = ""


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
