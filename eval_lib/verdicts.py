"""
verdicts.py — Bug 4 + Bug 5 fix.

Bug 4: index skew. The baseline did:

    const validVerdicts = verdicts.filter(Boolean)
    validVerdicts.forEach((v, i) => { const { stem, dim } = tasks[i] ... })

When any judge returns null, `filter(Boolean)` shifts indices and every later
verdict is attributed to the WRONG task — a silent tally corruption.

Fix: bind {stem, dim, verdict} together at creation time, never re-index by a
filtered position. Bug 5 (agents hallucinating file paths) is addressed by
`inline_for_judge`, which forces the actual text into the judge payload.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Task:
    stem: str
    dim: str          # dimension: numbers | names | english | dropouts ...
    ref_text: str
    hyp_text: str


@dataclass
class BoundVerdict:
    stem: str
    dim: str
    verdict: Optional[dict]  # None if the judge failed for this task


def bind_verdicts(tasks: list[Task], verdicts: list[Optional[dict]]) -> list[BoundVerdict]:
    """Zip tasks with their verdicts BY POSITION OF ISSUE, keeping nulls in place.

    `verdicts[i]` is the result for `tasks[i]` — we never compact the list, so a
    null judge result stays attached to its own task instead of stealing the
    next task's identity.
    """
    if len(verdicts) != len(tasks):
        raise ValueError(
            f"verdict/task length mismatch: {len(verdicts)} vs {len(tasks)} "
            "(do NOT filter(Boolean) before binding — that is Bug 4)"
        )
    return [BoundVerdict(stem=t.stem, dim=t.dim, verdict=v) for t, v in zip(tasks, verdicts)]


def tally(bound: list[BoundVerdict]) -> dict[str, dict]:
    """Aggregate verdict scores per dimension, ignoring (but counting) nulls."""
    out: dict[str, dict] = {}
    for bv in bound:
        slot = out.setdefault(bv.dim, {"score": 0, "n": 0, "missing": 0})
        if bv.verdict is None:
            slot["missing"] += 1
            continue
        slot["score"] += int(bv.verdict.get("score", 0))
        slot["n"] += 1
    return out


def inline_for_judge(task: Task, max_chars: int = 4000) -> str:
    """Bug 5 fix: build a judge prompt with the ACTUAL text inlined, so a
    workflow agent never has to read a path (and never hallucinates it)."""
    ref = task.ref_text[:max_chars]
    hyp = task.hyp_text[:max_chars]
    return (
        f"Dimension: {task.dim}\nStem: {task.stem}\n"
        f"--- REFERENCE ---\n{ref}\n"
        f"--- HYPOTHESIS ---\n{hyp}\n"
        f"Score 0-10 how well the hypothesis preserves the '{task.dim}' content. "
        f"Return JSON: {{\"score\": <int>, \"why\": <str>}}."
    )
