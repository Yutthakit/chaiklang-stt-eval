r"""
chunks.py — Bug 2 fix + reuse of the drain_patch chunk pattern.

The baseline tried to find a reference section with:

    per_file["reference_section_chars"] = sum(1 for _ in ref_text if _ in stem) or 0

which counts characters of ref_text that happen to appear *anywhere* in the
stem string — pure garbage between 0 and len(stem).

The brief says: reusable parts exist — `drain_patch.py`'s chunk regex
`\*\*\[([\d:]+)\]\*\*`. So we DON'T reinvent: we parse the transcript into
timestamped chunks and select the section by stem/timestamp.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Reused verbatim from drain_patch.py (per the brief's "DON'T reinvent" list).
CHUNK_RE = re.compile(r"\*\*\[([\d:]+)\]\*\*")


@dataclass
class Chunk:
    timestamp: str   # e.g. "00:12" or "1:02:33"
    text: str        # body until the next marker


def parse_chunks(transcript: str) -> list[Chunk]:
    """Split a transcript on **[mm:ss]** markers into timestamped chunks."""
    if not transcript:
        return []
    chunks: list[Chunk] = []
    matches = list(CHUNK_RE.finditer(transcript))
    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(transcript)
        chunks.append(Chunk(timestamp=m.group(1), text=transcript[start:end].strip()))
    return chunks


def section_for_stem(transcript: str, stem: str) -> str:
    """Bug 2 fix: extract the reference section that matches a hypothesis stem.

    Stems are named like ``c40-...-00.12`` or ``...-001`` — we pull the trailing
    timestamp/index and align to the matching chunk. Falls back to the whole
    transcript only when no marker matches (and says so via empty -> caller).
    """
    chunks = parse_chunks(transcript)
    if not chunks:
        return transcript.strip()

    # try timestamp embedded in the stem, e.g. "00.12" / "00:12" / "0-12"
    ts = re.search(r"(\d{1,2})[.:_-](\d{2})(?:[.:_-](\d{2}))?$", stem or "")
    if ts:
        want = ":".join(p for p in ts.groups() if p)
        for c in chunks:
            if c.timestamp == want or c.timestamp.lstrip("0:") == want.lstrip("0:"):
                return c.text

    # try a trailing integer index, e.g. "...-3" -> 3rd chunk
    idx = re.search(r"(\d+)$", stem or "")
    if idx:
        i = int(idx.group(1))
        if 0 <= i < len(chunks):
            return chunks[i].text

    return ""  # explicit "no match" — caller decides, never silently wrong
