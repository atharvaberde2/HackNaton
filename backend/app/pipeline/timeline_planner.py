"""Generate a phased timeline with explicit dependencies."""
from app.llm import chat_json
from app.logging_utils import log

TIMELINE_PROMPT = """You are planning the calendar timeline for a wet-lab experiment.

PARSED HYPOTHESIS:
- intervention   : {intervention}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- domain         : {domain}

PROTOCOL STEPS:
{protocol_text}

Group the protocol into 4-7 named phases (e.g. "Procurement", "Cell prep", "Treatment",
"Readout", "Analysis"). For each phase:
- duration_days: realistic calendar days, accounting for incubations, shipping, weekends
- depends_on  : list of phase names that must finish first
- deliverable : what concrete artifact / state the phase produces

Be honest about long blocks (cell expansion, mouse acclimation, antibody shipping
can each take 1-3 weeks). Procurement should always be phase 1 if reagents are needed.

Return ONLY valid JSON:
{{
  "phases": [
    {{
      "name": "<phase name>",
      "duration_days": <int>,
      "depends_on": ["<other phase name>", "..."],
      "deliverable": "<what is produced by end of phase>"
    }}
  ]
}}
"""


def _critical_path(phases: list[dict]) -> int:
    """Longest-path through the dependency DAG by name."""
    by_name = {p["name"]: p for p in phases}
    memo: dict[str, int] = {}

    def longest_to(name: str) -> int:
        if name in memo:
            return memo[name]
        p = by_name.get(name)
        if not p:
            return 0
        deps = [d for d in p.get("depends_on", []) if d in by_name]
        base = max((longest_to(d) for d in deps), default=0)
        memo[name] = base + int(p.get("duration_days", 0) or 0)
        return memo[name]

    return max((longest_to(n) for n in by_name), default=0)


def plan_timeline(parsed: dict, protocol: list[dict]) -> dict:
    log("timeline", "generating timeline")
    protocol_text = "\n".join(
        f"Step {s['step']}. {s['title']}" for s in protocol
    ) or "No protocol steps generated."

    result = chat_json(
        TIMELINE_PROMPT.format(
            intervention=parsed.get("intervention", "unspecified"),
            model_system=parsed.get("model_system", "unspecified"),
            outcome_metric=parsed.get("outcome_metric", "unspecified"),
            domain=parsed.get("domain", "unspecified"),
            protocol_text=protocol_text,
        ),
        stage="timeline",
    )

    raw = result.get("phases") or []
    phases = []
    for p in raw:
        if not isinstance(p, dict):
            continue
        name = str(p.get("name", "")).strip()
        if not name:
            continue
        try:
            dur = int(p.get("duration_days", 0))
        except (TypeError, ValueError):
            dur = 0
        phases.append({
            "name": name,
            "duration_days": max(dur, 1),
            "depends_on": [str(d).strip() for d in (p.get("depends_on") or []) if str(d).strip()],
            "deliverable": str(p.get("deliverable", "")).strip(),
        })

    total = sum(p["duration_days"] for p in phases)
    crit = _critical_path(phases)

    log("timeline", f"→ {len(phases)} phases | total={total}d | critical_path={crit}d")
    return {
        "phases": phases,
        "total_days": total,
        "critical_path_days": crit,
    }
