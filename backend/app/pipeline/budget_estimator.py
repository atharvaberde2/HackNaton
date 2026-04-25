"""Roll up materials + labor + overhead into a budget."""
from collections import defaultdict

from app.logging_utils import log

LABOR_RATE_USD_PER_DAY = 350.0   # loaded postdoc/RA day rate, US/UK ballpark
WORKING_DAYS_FRACTION = 0.5      # active work over calendar days
OVERHEAD_PCT = 0.25              # institutional overhead on direct costs


def estimate_budget(materials: list[dict], timeline: dict) -> dict:
    materials_total = round(sum(m.get("line_total_usd", 0.0) for m in materials), 2)

    calendar_days = int(timeline.get("total_days", 0) or 0)
    working_days = max(1, round(calendar_days * WORKING_DAYS_FRACTION))
    labor_total = round(working_days * LABOR_RATE_USD_PER_DAY, 2)

    direct = materials_total + labor_total
    overhead = round(direct * OVERHEAD_PCT, 2)
    total = round(direct + overhead, 2)

    by_category: dict[str, float] = defaultdict(float)
    for m in materials:
        by_category[m.get("category", "reagent")] += m.get("line_total_usd", 0.0)

    categories = [
        {"name": cat, "subtotal_usd": round(amt, 2)}
        for cat, amt in sorted(by_category.items(), key=lambda x: -x[1])
    ]
    categories.append({"name": "labor", "subtotal_usd": labor_total})
    categories.append({"name": "overhead", "subtotal_usd": overhead})

    log("budget",
        f"materials=${materials_total} labor=${labor_total} ({working_days}d active) "
        f"overhead=${overhead} → total=${total}")

    return {
        "materials_usd": materials_total,
        "labor_usd": labor_total,
        "overhead_usd": overhead,
        "total_usd": total,
        "categories": categories,
        "assumptions": [
            f"Labor rate ${LABOR_RATE_USD_PER_DAY:.0f}/day (loaded postdoc/RA equivalent)",
            f"Active work = {int(WORKING_DAYS_FRACTION*100)}% of calendar days "
            f"({working_days} working days of {calendar_days} calendar days)",
            f"Institutional overhead {int(OVERHEAD_PCT*100)}% on direct costs",
            "Catalog prices are LLM estimates — verify with supplier before ordering",
        ],
    }
