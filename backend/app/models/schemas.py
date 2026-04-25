from pydantic import BaseModel
from typing import Literal, Optional
from enum import Enum


# ── Phase 1 ─────────────────────────────────────────────────────────────────

class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    REFUTED = "REFUTED"
    UNCERTAIN = "UNCERTAIN"


class EvidenceChunk(BaseModel):
    id: str
    url: str
    text: str
    source_type: str
    stance: Literal["SUPPORTS", "REFUTES", "NEUTRAL"]
    speech_type: Literal["ASSERTION", "REPORTING", "CONDITIONAL"]
    source_prior: float
    evidence_prior: float
    weight: float


class SubClaimResult(BaseModel):
    sub_claim: str
    verdict: str
    confidence: float
    reasoning: str
    stronger_side: str
    llm_confidence: float
    auth_verdict: str
    auth_confidence: float
    penalty_auth: float
    penalty_asymmetry: float
    supporting_chunks: list[EvidenceChunk]
    refuting_chunks: list[EvidenceChunk]
    scholarly_sup_yield: int
    scholarly_ref_yield: int


class RetrievalStats(BaseModel):
    web_supportive_yield: int
    web_refutative_yield: int
    scholarly_supportive_yield: int
    scholarly_refutative_yield: int


# ── Phase 2 (types reserved; pipeline not yet implemented) ──────────────────

class MutationType(str, Enum):
    FAITHFUL = "FAITHFUL"
    QUALIFIER_ADDED = "QUALIFIER_ADDED"
    QUALIFIER_DROPPED = "QUALIFIER_DROPPED"
    ENTITY_SWAPPED = "ENTITY_SWAPPED"
    QUANTIFIER_STRENGTHENED = "QUANTIFIER_STRENGTHENED"
    CAUSAL_UPGRADE = "CAUSAL_UPGRADE"
    SCOPE_EXPANDED = "SCOPE_EXPANDED"
    RESTATED_AS_REFUTATION = "RESTATED_AS_REFUTATION"


class EventRole(str, Enum):
    ORIGIN_CANDIDATE = "ORIGIN_CANDIDATE"
    PROPAGATION = "PROPAGATION"
    MUTATION = "MUTATION"
    REFUTATION = "REFUTATION"
    REPEATER = "REPEATER"


class TimelineEvent(BaseModel):
    id: str
    url: str
    title: str
    source_type: str
    publication_date: str
    date_source: Literal["metadata", "openalex", "pubmed", "wayback", "gdelt", "exa"]
    date_confidence: float
    quote: str
    role: EventRole
    mutation_type: Optional[MutationType] = None
    mutation_description: Optional[str] = None
    distance_from_origin_days: Optional[int] = None


class ClaimTimeline(BaseModel):
    claim: str
    first_assertion: Optional[TimelineEvent] = None
    key_mutations: list[TimelineEvent]
    refutation_event: Optional[TimelineEvent] = None
    current_repeaters: list[TimelineEvent]
    all_events: list[TimelineEvent]
    coverage_note: str


# ── Combined response ───────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    text: str
    include_timeline: bool = False


class AnalyzeResponse(BaseModel):
    claim: str
    sub_claims: list[SubClaimResult]
    overall_verdict: Verdict
    overall_confidence: float
    retrieval_stats: RetrievalStats
    refuting_source_ids: list[str]
    timeline: Optional[ClaimTimeline] = None
    latency_ms: int
    cost_usd: float
