"""
scorecard.py — produce the manifest `eval` sub-object from the brief.

Ties the pieces together into the exact schema the brief's manifest extension
plan specifies, so this drops into `manifest.json -> models.{backend}.eval`.
"""

from __future__ import annotations

import hashlib

from .metrics import wer, cer, classify_errors, glossary_f1


def lineage_hash(reference: str, hypothesis: str, eval_version: str) -> str:
    h = hashlib.sha256()
    h.update(eval_version.encode())
    h.update(b"\x00")
    h.update((reference or "").encode())
    h.update(b"\x00")
    h.update((hypothesis or "").encode())
    return "sha256:" + h.hexdigest()


def round4(x: float) -> float:
    return round(x, 4)


def score_file(
    reference: str,
    hypothesis: str,
    glossary: list[str] | None = None,
    *,
    eval_version: str = "v1",
    run_at: str = "",  # caller stamps the time (no clock in pure code)
) -> dict:
    """Score one transcript pair → the manifest eval sub-object."""
    glossary = glossary or []
    w = wer(reference, hypothesis)
    c = cer(reference, hypothesis)
    g = glossary_f1(reference, hypothesis, glossary)
    error_classes = classify_errors(w)

    # winner_dimensions = the dims with the FEWEST errors (best preserved)
    ranked = sorted(error_classes.items(), key=lambda kv: kv[1])
    winner_dimensions = [dim for dim, n in ranked if n == ranked[0][1] and ranked[0][1] == 0] or \
        [ranked[0][0]]

    return {
        "eval_version": eval_version,
        "run_at": run_at,
        "lineage_hash": lineage_hash(reference, hypothesis, eval_version),
        "scores": {
            "wer": round4(w.rate),
            "cer": round4(c.rate),
            "recall": round4(w.recall),
            "glossary_f1": round4(g["f1"]),
            "asr_errors": w.sub + w.dele + w.ins,
            "error_classes": error_classes,
            "n_ref_words": w.n_ref,
        },
        "winner_dimensions": winner_dimensions,
    }
