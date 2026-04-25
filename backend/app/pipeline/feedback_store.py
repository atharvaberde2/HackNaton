"""Persistent feedback store. When scientists correct a generated plan, those
corrections are stored and then injected as few-shot examples into the next
plan for a similar experiment type.

Storage: SQLite at backend/feedback.db. No external dependencies.
"""
import os
import json
import sqlite3
import time
from typing import Optional

from app.logging_utils import log

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "feedback.db")
DB_PATH = os.path.abspath(DB_PATH)

VALID_SECTIONS = {"parsed", "literature_qc", "protocol", "materials",
                  "timeline", "budget", "validation"}


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ts              REAL    NOT NULL,
                hypothesis      TEXT    NOT NULL,
                domain          TEXT    NOT NULL,
                experiment_type TEXT    NOT NULL,
                section         TEXT    NOT NULL,
                original        TEXT    NOT NULL,
                correction      TEXT    NOT NULL,
                rationale       TEXT    NOT NULL DEFAULT '',
                scientist_id    TEXT    NOT NULL DEFAULT 'anon'
            )
        """)
        c.execute("CREATE INDEX IF NOT EXISTS idx_fb_type    ON feedback(experiment_type)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_fb_section ON feedback(section)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_fb_domain  ON feedback(domain)")


def derive_experiment_type(parsed: dict) -> str:
    """A coarse fingerprint that groups related hypotheses (for few-shot lookup)."""
    domain = (parsed.get("domain") or "other").lower().strip()
    intervention = (parsed.get("intervention") or "").lower().strip()
    model_system = (parsed.get("model_system") or "").lower().strip()
    return f"{domain}::{intervention[:60]}::{model_system[:40]}"


def add_feedback(hypothesis: str, parsed: dict, section: str,
                 original: str, correction: str,
                 rationale: str = "", scientist_id: str = "anon") -> int:
    if section not in VALID_SECTIONS:
        raise ValueError(f"section must be one of {sorted(VALID_SECTIONS)}")
    init_db()
    exp_type = derive_experiment_type(parsed)
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO feedback
               (ts, hypothesis, domain, experiment_type, section, original, correction, rationale, scientist_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (time.time(), hypothesis, parsed.get("domain", "other"), exp_type,
             section, original, correction, rationale, scientist_id),
        )
        new_id = cur.lastrowid
    log("feedback", f"stored id={new_id} section={section} type={exp_type[:60]!r}")
    return new_id


def get_relevant_feedback(parsed: dict, section: str, *, limit: int = 4) -> list[dict]:
    """Return prior corrections for similar experiments + section, newest first.
    Matching strategy: exact experiment_type wins; falls back to same domain."""
    if section not in VALID_SECTIONS:
        return []
    init_db()
    exp_type = derive_experiment_type(parsed)
    domain = parsed.get("domain", "other")

    with _conn() as c:
        rows = c.execute(
            """SELECT id, ts, original, correction, rationale, experiment_type
                 FROM feedback
                WHERE section = ? AND experiment_type = ?
                ORDER BY ts DESC LIMIT ?""",
            (section, exp_type, limit),
        ).fetchall()
        if len(rows) < limit:
            need = limit - len(rows)
            extra = c.execute(
                """SELECT id, ts, original, correction, rationale, experiment_type
                     FROM feedback
                    WHERE section = ? AND domain = ? AND experiment_type != ?
                    ORDER BY ts DESC LIMIT ?""",
                (section, domain, exp_type, need),
            ).fetchall()
            rows = list(rows) + list(extra)

    out = [dict(r) for r in rows]
    if out:
        log("feedback", f"loaded {len(out)} prior corrections for section={section}")
    return out


def list_feedback(limit: int = 50) -> list[dict]:
    init_db()
    with _conn() as c:
        rows = c.execute(
            "SELECT id, ts, hypothesis, domain, section, original, correction, rationale "
            "FROM feedback ORDER BY ts DESC LIMIT ?", (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def render_few_shot_block(feedback: list[dict]) -> str:
    """Format feedback rows as a prompt block to inject into a generator."""
    if not feedback:
        return ""
    lines = [
        "PRIOR SCIENTIST CORRECTIONS — FOLLOW THESE PATTERNS:",
        "(These are real edits made by domain experts on previous plans for similar experiments.",
        " Use them to avoid repeating the same mistakes.)",
        "",
    ]
    for i, fb in enumerate(feedback, 1):
        lines.append(f"  [{i}] WRONG: {fb['original'][:300]}")
        lines.append(f"      RIGHT: {fb['correction'][:300]}")
        if fb.get("rationale"):
            lines.append(f"      WHY  : {fb['rationale'][:200]}")
        lines.append("")
    return "\n".join(lines)
