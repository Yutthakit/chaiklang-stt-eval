"""ChaiKlang STT-Eval — a correct, auditable Thai-aware STT evaluation lib.

Built for the Oracle School quiz (2026-06-09) as the continuation of Nat's
"STT Eval Baseline" brief. Fixes the 5 documented bugs; root cause = the Thai
tokenizer (Bug 1). See QUIZ.md.
"""

from .tokenize import tokenize, has_pythainlp
from .metrics import wer, cer, classify_errors, glossary_f1, EditResult
from .chunks import parse_chunks, section_for_stem, Chunk, CHUNK_RE
from .verdicts import Task, BoundVerdict, bind_verdicts, tally, inline_for_judge
from .scorecard import score_file, lineage_hash

__all__ = [
    "tokenize", "has_pythainlp",
    "wer", "cer", "classify_errors", "glossary_f1", "EditResult",
    "parse_chunks", "section_for_stem", "Chunk", "CHUNK_RE",
    "Task", "BoundVerdict", "bind_verdicts", "tally", "inline_for_judge",
    "score_file", "lineage_hash",
]
