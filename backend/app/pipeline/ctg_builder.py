"""Claim Tracing Graph builder.

Pure function — no LLM calls, no network. Walks an existing HypothesisTrace and
produces a node-link CTG suitable for SVG rendering on the frontend.

Graph shape:
    [root: hypothesis]
        ├── [sub_claim: mechanism]
        │       ├── [evidence: ... (strong/weak/theoretical/noise)]
        │       └── [weak_point: GRADE downgrade reason]
        ├── [sub_claim: magnitude]      ... and so on for all 5 axes
        └── [test: validation primary endpoint]    ← always emitted last

Each evidence node carries:
  - confidence (mapped from the per-evidence stance + axis certainty)
  - evidence_strength (strong_experimental / weak_indirect / theoretical / noise)
  - source_url for click-through

Each edge carries:
  - label (one-line "why")
  - assumption (load-bearing assumption)
  - confidence
"""
import re

from app.logging_utils import log

CERTAINTY_FROM_STANCE = {
    "supports": "moderate",
    "refutes": "low",
    "neutral": "low",
}

# Heuristic strength classifier — keyword scan over evidence quote.
_STRONG_PATTERNS = [
    r"\b(randomi[sz]ed|controlled trial|RCT|n\s*=\s*\d{2,}|p\s*<\s*0\.0\d+|"
    r"meta-analysis|systematic review|in\s*vivo|knockout|knockdown|"
    r"pre-?registered|replicat(?:ed|ion))\b",
]
_WEAK_PATTERNS = [
    r"\b(case[- ]control|cross[- ]sectional|observational|in\s*vitro\s*only|"
    r"single[- ]center|pilot|preliminary|n\s*=\s*[1-9](?:\D|$)|associated with|"
    r"correlation|cohort)\b",
]
_THEORY_PATTERNS = [
    r"\b(model|simulat|hypothesi[sz]ed|propose[sd]?|theoretical|in[- ]silico|"
    r"computational|mechanism\s+(?:is\s+)?suggest|review)\b",
]


def _classify_strength(quote: str) -> str:
    q = (quote or "").lower()
    if not q:
        return "noise"
    if any(re.search(p, q, re.I) for p in _STRONG_PATTERNS):
        return "strong_experimental"
    if any(re.search(p, q, re.I) for p in _WEAK_PATTERNS):
        return "weak_indirect"
    if any(re.search(p, q, re.I) for p in _THEORY_PATTERNS):
        return "theoretical"
    return "weak_indirect"   # default to weak rather than noise; we filtered upstream


def build_ctg(hypothesis: str, parsed: dict, hypothesis_trace: dict | None,
              validation: dict) -> dict:
    """Returns {nodes: [...], edges: [...]} matching the ClaimTracingGraph schema."""
    nodes: list[dict] = []
    edges: list[dict] = []

    root_id = "root"
    nodes.append({
        "id": root_id,
        "kind": "root",
        "label": "Hypothesis",
        "detail": hypothesis,
        "confidence": (hypothesis_trace or {}).get("overall_certainty", "moderate"),
        "evidence_strength": None,
        "source_url": "",
    })

    if not hypothesis_trace:
        log("ctg", "no trace — graph will only contain root + test node")
    else:
        for ax_idx, claim in enumerate((hypothesis_trace.get("sub_claims") or [])):
            axis = claim.get("axis", f"axis_{ax_idx}")
            ax_id = f"axis_{axis}"
            nodes.append({
                "id": ax_id,
                "kind": "sub_claim",
                "label": axis.replace("_", " ").title(),
                "detail": claim.get("sub_claim", ""),
                "confidence": claim.get("certainty", "moderate"),
                "evidence_strength": None,
                "source_url": "",
            })
            edges.append({
                "source": root_id,
                "target": ax_id,
                "label": f"requires {axis}",
                "assumption": (
                    "Hypothesis can only be true if this axis sub-claim holds."
                ),
                "confidence": claim.get("certainty", "moderate"),
            })

            # Evidence children
            for ev_idx, ev in enumerate((claim.get("top_evidence") or [])[:3]):
                ev_id = f"ev_{axis}_{ev_idx}"
                strength = _classify_strength(ev.get("quote", ""))
                # Refuting evidence is structurally a weak point against the axis,
                # but visually we keep it as evidence with low confidence; we add
                # an explicit weak_point only for GRADE downgrade reasons.
                nodes.append({
                    "id": ev_id,
                    "kind": "evidence",
                    "label": (ev.get("source_title") or ev.get("source_url") or "Evidence")[:80],
                    "detail": ev.get("quote", ""),
                    "confidence": CERTAINTY_FROM_STANCE.get(ev.get("stance", "neutral"), "moderate"),
                    "evidence_strength": strength,
                    "source_url": ev.get("source_url", ""),
                })
                edge_label = ev.get("stance", "neutral")
                edges.append({
                    "source": ax_id,
                    "target": ev_id,
                    "label": edge_label,
                    "assumption": (
                        f"This source's reported finding ({edge_label}) is methodologically applicable to the experiment as designed."
                    ),
                    "confidence": CERTAINTY_FROM_STANCE.get(edge_label, "moderate"),
                })

            # Weak-point children — one per GRADE downgrade reason.
            for w_idx, reason in enumerate((claim.get("downgrade_reasons") or [])[:3]):
                w_id = f"wk_{axis}_{w_idx}"
                nodes.append({
                    "id": w_id,
                    "kind": "weak_point",
                    "label": reason[:80],
                    "detail": reason,
                    "confidence": "low",
                    "evidence_strength": None,
                    "source_url": "",
                })
                edges.append({
                    "source": ax_id,
                    "target": w_id,
                    "label": "downgraded by",
                    "assumption": "GRADE-style downgrade reason that lowers our certainty in this axis.",
                    "confidence": "low",
                })

    # Test node — what we'll actually measure.
    test_id = "test_primary"
    primary_endpoint = (validation or {}).get("primary_endpoint", "Primary endpoint")
    test_detail_parts = [primary_endpoint]
    if (validation or {}).get("success_criteria"):
        test_detail_parts.append(f"Success: {validation['success_criteria']}")
    if (validation or {}).get("failure_criteria"):
        test_detail_parts.append(f"Failure: {validation['failure_criteria']}")
    nodes.append({
        "id": test_id,
        "kind": "test",
        "label": "Experimental test",
        "detail": " · ".join(test_detail_parts),
        "confidence": "high",
        "evidence_strength": None,
        "source_url": "",
    })
    edges.append({
        "source": root_id,
        "target": test_id,
        "label": "tested by",
        "assumption": "Measuring the primary endpoint discriminates between the hypothesis being true vs. false.",
        "confidence": "high",
    })

    log("ctg", f"→ {len(nodes)} nodes, {len(edges)} edges")
    return {"nodes": nodes, "edges": edges}
