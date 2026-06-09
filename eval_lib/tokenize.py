"""
tokenize.py — Bug 1 fix.

The baseline tokenizer was:

    re.findall(r"[฀-๿]+|[A-Za-z0-9]+", text)

`[฀-๿]+` greedily matches a whole contiguous Thai run as ONE token, because
Thai is written without spaces between words. An 8-word reference sentence
becomes 1 token, so WER/CER are computed against the wrong unit and are
meaningless.

Root cause (not a workaround): Thai word boundaries need a real tokenizer.
We use PyThaiNLP's `newmm` engine (issue #5). Latin/number runs are still
split on whitespace/word-boundaries so English + digits stay countable —
which matters because the main STT failure mode here is English/loanwords
mis-heard as similar-sounding Thai ("Obsidian" -> "ออกซิเจน").
"""

from __future__ import annotations

import re

try:
    from pythainlp.tokenize import word_tokenize as _newmm
    _HAS_PYTHAINLP = True
except Exception:  # pragma: no cover - only when dependency missing
    _HAS_PYTHAINLP = False

_THAI = re.compile(r"[฀-๿]")


def _has_thai(s: str) -> bool:
    return bool(_THAI.search(s))


def tokenize(text: str) -> list[str]:
    """Word-tokenize mixed Thai/English/number text into countable tokens.

    Thai segments -> PyThaiNLP newmm. Non-Thai -> whitespace/word split.
    Whitespace is never emitted as a token.
    """
    text = (text or "").strip()
    if not text:
        return []

    if _has_thai(text) and _HAS_PYTHAINLP:
        return [t for t in _newmm(text, engine="newmm", keep_whitespace=False) if t.strip()]

    # Fallback (no Thai, or PyThaiNLP unavailable): keep Latin/number runs whole.
    # Documented so a reviewer knows WER on Thai is only trustworthy with PyThaiNLP.
    return re.findall(r"[A-Za-z0-9]+|[฀-๿]+|[^\sA-Za-z0-9฀-๿]", text)


def has_pythainlp() -> bool:
    """Expose dependency state so callers/tests can assert trustworthiness."""
    return _HAS_PYTHAINLP
