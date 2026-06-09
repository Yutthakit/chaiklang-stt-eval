"""
metrics.py — WER / CER and STT-meaningful error breakdown.

Pure functions, no I/O. WER/CER are computed with a standard
Levenshtein alignment over the *correctly tokenized* sequences (Bug 1 must be
fixed upstream for these to mean anything). `jiwer` is the production drop-in;
we implement it directly so the repo runs with one dependency (pythainlp) and
so the metric is auditable for the quiz.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .tokenize import tokenize


@dataclass
class EditResult:
    sub: int = 0
    dele: int = 0  # deletions (ref word missing from hyp)
    ins: int = 0
    hits: int = 0
    n_ref: int = 0
    # aligned operations as (op, ref_tok, hyp_tok); op in {hit,sub,del,ins}
    ops: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def rate(self) -> float:
        """Edit rate = (S + D + I) / N_ref. This is WER or CER depending on unit."""
        if self.n_ref == 0:
            return 0.0 if (self.sub + self.dele + self.ins) == 0 else 1.0
        return (self.sub + self.dele + self.ins) / self.n_ref

    @property
    def recall(self) -> float:
        """Fraction of reference units correctly recognized = hits / N_ref."""
        if self.n_ref == 0:
            return 1.0
        return self.hits / self.n_ref


def _levenshtein(ref: list[str], hyp: list[str]) -> EditResult:
    """Word/char-level Levenshtein with backtrace to label S/D/I/hit."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(
                d[i - 1][j] + 1,        # deletion
                d[i][j - 1] + 1,        # insertion
                d[i - 1][j - 1] + cost,  # sub or hit
            )

    # backtrace
    res = EditResult(n_ref=n)
    i, j = n, m
    rev_ops: list[tuple[str, str, str]] = []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and d[i][j] == d[i - 1][j - 1]:
            res.hits += 1
            rev_ops.append(("hit", ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + 1:
            res.sub += 1
            rev_ops.append(("sub", ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            res.dele += 1
            rev_ops.append(("del", ref[i - 1], ""))
            i -= 1
        else:
            res.ins += 1
            rev_ops.append(("ins", "", hyp[j - 1]))
            j -= 1
    res.ops = list(reversed(rev_ops))
    return res


def wer(reference: str, hypothesis: str) -> EditResult:
    """Word Error Rate over PyThaiNLP-tokenized words."""
    return _levenshtein(tokenize(reference), tokenize(hypothesis))


def cer(reference: str, hypothesis: str) -> EditResult:
    """Character Error Rate (whitespace ignored)."""
    r = [c for c in (reference or "") if not c.isspace()]
    h = [c for c in (hypothesis or "") if not c.isspace()]
    return _levenshtein(r, h)


_LATIN = re.compile(r"[A-Za-z]")
_DIGIT = re.compile(r"[0-9]")


def classify_errors(result: EditResult) -> dict[str, int]:
    """Bucket substitution/deletion errors by the dimensions Nat's brief cares
    about: numbers, english, thai. (English/loanword + number mishears are the
    known Thai-STT failure mode — "Obsidian" -> "ออกซิเจน".)"""
    buckets = {"english": 0, "numbers": 0, "thai": 0, "other": 0}
    for op, ref_tok, _ in result.ops:
        if op not in ("sub", "del"):
            continue
        if _DIGIT.search(ref_tok):
            buckets["numbers"] += 1
        elif _LATIN.search(ref_tok):
            buckets["english"] += 1
        elif any("฀" <= c <= "๿" for c in ref_tok):
            buckets["thai"] += 1
        else:
            buckets["other"] += 1
    return buckets


def glossary_f1(reference: str, hypothesis: str, glossary: list[str]) -> dict[str, float]:
    """Precision/recall/F1 of must-get glossary terms (names, brands, English).

    A term counts as recalled if it appears in BOTH ref and hyp. This protects
    the high-value tokens that WER averages away.
    """
    ref_l, hyp_l = (reference or "").lower(), (hypothesis or "").lower()
    in_ref = [g for g in glossary if g.lower() in ref_l]
    if not in_ref:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0, "n_terms": 0}
    recalled = [g for g in in_ref if g.lower() in hyp_l]
    # precision: of glossary terms the hyp produced, how many were actually in ref
    in_hyp = [g for g in glossary if g.lower() in hyp_l]
    correct = [g for g in in_hyp if g.lower() in ref_l]
    recall = len(recalled) / len(in_ref)
    precision = (len(correct) / len(in_hyp)) if in_hyp else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "n_terms": len(in_ref)}
