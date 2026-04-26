"""Workforce / personnel planner.

ONE LLM call. Given parsed hypothesis + protocol steps + timeline, return a
WorkforcePlan dict: total FTE-hours, headcount, roles with hours +
responsibilities + bottleneck flag, plain-english bottlenecks, summary paragraph.

Goal: make operational feasibility EXPLICIT — a PhD reading this should know
exactly who they need, for how long, and where the human-expertise bottlenecks
are on the critical path.
"""
from app.llm import chat_json
from app.logging_utils import log

VALID_ROLES = {
    "PhD researcher", "Postdoctoral fellow", "Lab technician", "Research associate",
    "Instrumentation specialist", "Biostatistician", "Bioinformatician",
    "Veterinary technician", "Animal facility staff", "Cell-culture specialist",
    "Microscopy / imaging specialist", "Flow cytometry specialist",
    "Molecular biologist", "Biochemist", "Project manager", "Quality assurance",
}

PROMPT = """You are a senior PI estimating the workforce required to execute a wet-lab experiment. Be concrete: a PhD student must be able to use this directly to staff their grant.

PARSED HYPOTHESIS:
- intervention   : {intervention}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- domain         : {domain}

PROTOCOL STEPS:
{protocol_text}

TIMELINE: {total_days} calendar days, {critical_path_days} on the critical path.

Estimate the workforce required. Pick roles ONLY from this set:
{role_list}

For each role list:
  - role
  - headcount       — n people needed concurrently
  - fte_hours       — total person-hours of THIS role across the project
                      (be honest about animal husbandry, cell-culture maintenance,
                       analysis, writing — these accumulate fast)
  - responsibilities — 2-4 short bullets, each tied to specific protocol step ranges
                      where possible (e.g. "Steps 3-5: cell thawing & seeding")
  - bottleneck      — true if this role's expertise is on the critical path
                      AND can't be substituted by another listed role

Also list 2-4 plain-english bottleneck callouts ("Microscopy specialist availability gates step 7 imaging; without them, the readout slips by a week").

Finally produce a one-paragraph SUMMARY (≤ 110 words) the PI can drop into a grant proposal staffing section.

Return ONLY valid JSON:
{{
  "roles": [
    {{"role": "...", "headcount": 1, "fte_hours": 80, "responsibilities": ["...", "..."], "bottleneck": true}}
  ],
  "bottlenecks": ["...", "..."],
  "summary": "..."
}}
"""


def plan_workforce(parsed: dict, protocol_steps: list[dict], timeline: dict) -> dict:
    proto_lines = []
    for s in protocol_steps[:14]:
        proto_lines.append(f"  Step {s.get('step','?')}. {s.get('title','')}: {s.get('description','')[:160]}")
    proto = "\n".join(proto_lines) if proto_lines else "  [no steps]"

    total_days = int(timeline.get("total_days") or 0)
    critical = int(timeline.get("critical_path_days") or 0)

    role_list = ", ".join(sorted(VALID_ROLES))

    log("workforce", f"planning workforce for {len(protocol_steps)} steps, {total_days}d total")
    result = chat_json(
        PROMPT.format(
            protocol_text=proto,
            total_days=total_days,
            critical_path_days=critical,
            role_list=role_list,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "model_system", "outcome_metric", "domain")},
        ),
        stage="workforce",
    )

    raw_roles = result.get("roles") or []
    roles: list[dict] = []
    total_fte = 0.0
    total_head = 0
    for r in raw_roles:
        if not isinstance(r, dict):
            continue
        name = str(r.get("role", "")).strip()
        if not name:
            continue
        # Normalise to whitelist when possible
        if name not in VALID_ROLES:
            for v in VALID_ROLES:
                if v.lower().split()[0] == name.lower().split()[0]:
                    name = v
                    break
        try:
            headcount = max(1, int(r.get("headcount", 1)))
        except (TypeError, ValueError):
            headcount = 1
        try:
            hours = max(0.0, float(r.get("fte_hours", 0)))
        except (TypeError, ValueError):
            hours = 0.0
        responsibilities = [str(b).strip() for b in (r.get("responsibilities") or []) if str(b).strip()]
        bottleneck = bool(r.get("bottleneck", False))
        roles.append({
            "role": name,
            "headcount": headcount,
            "fte_hours": round(hours, 1),
            "responsibilities": responsibilities[:4],
            "bottleneck": bottleneck,
        })
        total_fte += hours
        total_head += headcount

    bottlenecks = [str(b).strip() for b in (result.get("bottlenecks") or []) if str(b).strip()][:6]
    summary = str(result.get("summary", "")).strip()

    log("workforce", f"→ {len(roles)} roles | {total_head} concurrent FTE | {total_fte:.0f} h")
    return {
        "total_fte_hours": round(total_fte, 1),
        "total_headcount": total_head,
        "roles": roles,
        "bottlenecks": bottlenecks,
        "summary": summary,
    }
