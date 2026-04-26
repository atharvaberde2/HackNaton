"""Risk register builder.

ONE LLM call. Given the assembled plan, return a Risk Register: ordered failure
modes × likelihood × impact × mitigation × detection. PhD-grade rigor: each
risk must include a concrete detection signal (so the team knows when a risk
has actually materialised).
"""
from app.llm import chat_json
from app.logging_utils import log

PROMPT = """You are a risk officer reviewing a wet-lab experiment plan. Produce an ordered Risk Register that a PhD student could use to defend the proposal at qualifying exams or to flag operational risks to a CRO.

PARSED HYPOTHESIS:
- intervention   : {intervention}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- threshold      : {threshold}
- domain         : {domain}

PROTOCOL (top steps):
{protocol_summary}

VALIDATION:
{validation_summary}

REALISM-LINTER FLAGS:
{realism_summary}

FEASIBILITY-CHECK FLAGS:
{feasibility_summary}

WEAKEST AXIS (from hypothesis trace): {weakest_axis_callout}

Produce 5–8 risks ordered most-severe first. For each:
  - title       — short noun phrase ("Cell-line authentication drift")
  - description — 1-2 sentences naming exactly how this risk plays out
  - likelihood  — "high" | "medium" | "low"
  - impact      — "high" | "medium" | "low"
  - mitigation  — 1-2 concrete sentences (named protocol changes, redundant
                  controls, alternative supplier, statistical rescue plan)
  - detection   — 1 sentence: the SIGNAL the team will see if this risk
                  materialises (e.g. "Trypan-blue viability < 70% in untreated control")

Then assign overall_risk: "high" | "medium" | "low" — high if any item is
high/high; medium if any item is high/medium or medium/medium; low otherwise.
Include a one-paragraph summary the PI can cite in the limitations section.

Return ONLY valid JSON:
{{
  "items": [
    {{"title": "...", "description": "...", "likelihood": "...", "impact": "...",
      "mitigation": "...", "detection": "..."}}
  ],
  "overall_risk": "...",
  "summary": "..."
}}
"""

VALID_LIK = {"high", "medium", "low"}


def _summarise_realism(flags: list[dict]) -> str:
    if not flags:
        return "  (none)"
    lines = []
    for f in flags[:8]:
        lines.append(f"  [{f.get('severity','?')}] {f.get('category','?')}: {f.get('message','')[:140]}")
    return "\n".join(lines)


def _summarise_feasibility(flags: list[dict]) -> str:
    if not flags:
        return "  (none)"
    lines = []
    for f in flags[:8]:
        lines.append(f"  [{f.get('verdict','?')}] {f.get('source','?')} {f.get('target','')}: {f.get('message','')[:120]}")
    return "\n".join(lines)


def build_risk_register(parsed: dict, protocol_steps: list[dict],
                        validation: dict, realism_flags: list[dict],
                        feasibility_flags: list[dict],
                        hypothesis_trace: dict | None) -> dict:
    proto_lines = [
        f"  Step {s.get('step','?')}. {s.get('title','')}: {s.get('description','')[:140]}"
        for s in protocol_steps[:8]
    ]
    proto = "\n".join(proto_lines) if proto_lines else "  [no steps]"

    val_lines = [
        f"  primary_endpoint: {validation.get('primary_endpoint','')}",
        f"  success_criteria: {validation.get('success_criteria','')}",
        f"  failure_criteria: {validation.get('failure_criteria','')}",
        f"  statistical_test: {validation.get('statistical_test','')}",
        f"  sample_size_rationale: {validation.get('sample_size_rationale','')[:160]}",
    ]
    val_summary = "\n".join(val_lines)

    weakest = (hypothesis_trace or {}).get("weakest_axis_callout") or "(none)"

    log("risk", "building risk register")
    result = chat_json(
        PROMPT.format(
            protocol_summary=proto,
            validation_summary=val_summary,
            realism_summary=_summarise_realism(realism_flags),
            feasibility_summary=_summarise_feasibility(feasibility_flags),
            weakest_axis_callout=weakest,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "model_system", "outcome_metric", "threshold", "domain")},
        ),
        stage="risk",
    )

    items_raw = result.get("items") or []
    items: list[dict] = []
    for r in items_raw:
        if not isinstance(r, dict):
            continue
        title = str(r.get("title", "")).strip()
        if not title:
            continue
        likelihood = str(r.get("likelihood", "medium")).strip().lower()
        if likelihood not in VALID_LIK:
            likelihood = "medium"
        impact = str(r.get("impact", "medium")).strip().lower()
        if impact not in VALID_LIK:
            impact = "medium"
        items.append({
            "title": title[:120],
            "description": str(r.get("description", "")).strip(),
            "likelihood": likelihood,
            "impact": impact,
            "mitigation": str(r.get("mitigation", "")).strip(),
            "detection": str(r.get("detection", "")).strip(),
        })

    overall = str(result.get("overall_risk", "medium")).strip().lower()
    if overall not in VALID_LIK:
        # Derive deterministically if the LLM gave us garbage
        overall = "low"
        for it in items:
            if it["likelihood"] == "high" and it["impact"] == "high":
                overall = "high"
                break
            if (it["likelihood"], it["impact"]) in {("high", "medium"), ("medium", "high"), ("medium", "medium")}:
                overall = "medium"

    summary = str(result.get("summary", "")).strip()
    log("risk", f"→ {len(items)} risks | overall={overall}")
    return {
        "items": items,
        "overall_risk": overall,
        "summary": summary,
    }


def build_method_checklist(plan_dict: dict) -> list[dict]:
    """Pure function: which sections of the scientific method are populated?
    Returns a list[MethodChecklistItem] dict."""
    pl = plan_dict
    out: list[dict] = []

    def add(section: str, populated: bool, note: str = ""):
        out.append({"section": section, "populated": bool(populated), "note": note})

    add("Hypothesis (refined)", bool((pl.get("hypothesis") or "").strip()),
        "Original user hypothesis + parsed structured form.")
    add("Claim Tracing Graph", bool((pl.get("ctg") or {}).get("nodes")),
        "5-axis decomposition rendered as a node-link graph with evidence + weak-point children.")
    add("Literature validation", bool((pl.get("literature_qc") or {}).get("references")),
        "OpenAlex / Semantic Scholar / PubMed novelty signal with ≤ 3 closest references.")
    add("Experimental design", bool((pl.get("synopsis") or {}).get("rows")),
        "Page-1 study design synopsis (test system, group sizes, route/dose/freq, endpoints).")
    add("Materials + resources", bool(pl.get("materials")),
        "Per-line confidence (HIGH/MEDIUM/LOW) with cross-supplier price quotes.")
    add("Protocol", bool((pl.get("protocol") or {}).get("steps")),
        "Step-by-step procedure with verbatim source excerpts and explicit adaptations.")
    add("Workforce + logistics", bool((pl.get("workforce") or {}).get("roles")),
        "Roles, headcount, FTE-hours, bottleneck callouts.")
    add("Budget", bool(pl.get("budget")),
        "Categorised line-item budget with assumptions.")
    add("Timeline", bool((pl.get("timeline") or {}).get("phases")),
        "Phased Gantt-style timeline with critical path.")
    add("Validation criteria", bool((pl.get("validation") or {}).get("primary_endpoint")),
        "Primary endpoint + success / failure criteria + statistical test + sample size rationale.")
    add("Risk / failure analysis", bool((pl.get("risk_register") or {}).get("items")),
        "Risk register: failure modes × likelihood × impact × mitigation × detection signal.")
    add("Conclusion", bool((pl.get("narrative") or {}).get("conclusion")),
        "PhD-style proposal narrative with abstract, sectioned prose, and conclusion.")
    return out
