"""
Proof for every bug fix in the brief. "I tested this", not "I theorized this".
Run: uv run pytest -q   (or)   python3 -m pytest -q
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval_lib import (  # noqa: E402
    tokenize, has_pythainlp, wer, cer, classify_errors, glossary_f1,
    parse_chunks, section_for_stem, Task, bind_verdicts, tally,
    score_file,
)


# ---- Bug 1: Thai tokenizer must NOT collapse a run into one token ----
def test_bug1_thai_tokenizes_into_words():
    sent = "ผมเป็นออราเคิลตัวกลางคอยประสานงานให้ทุกคน"
    toks = tokenize(sent)
    if has_pythainlp():
        assert len(toks) >= 6, f"expected many words, got {toks}"
    # the old regex would give exactly 1; we must beat that whenever pythainlp is present
    assert toks != [sent] or not has_pythainlp()


def test_bug1_makes_wer_meaningful():
    # one Thai word wrong out of several -> WER should be a small fraction, not 0 or 1
    ref = "วันนี้ อากาศ ดี มาก"
    hyp = "วันนี้ อากาศ ดี น้อย"
    r = wer(ref, hyp)
    if has_pythainlp():
        assert 0 < r.rate < 1, r.rate
        assert r.sub >= 1


# ---- WER/CER correctness on a known English case (engine-independent) ----
def test_wer_known_values():
    r = wer("the quick brown fox", "the quik brown")  # 1 sub + 1 del over 4 = 0.5
    assert r.n_ref == 4
    assert r.sub == 1 and r.dele == 1 and r.ins == 0
    assert abs(r.rate - 0.5) < 1e-9
    assert abs(r.recall - 0.5) < 1e-9  # 2 hits / 4


def test_cer_counts_chars_ignoring_space():
    c = cer("abc", "abd")
    assert c.n_ref == 3 and c.sub == 1
    assert abs(c.rate - (1 / 3)) < 1e-9


def test_perfect_match_is_zero():
    assert wer("hello world", "hello world").rate == 0.0


# ---- Bug 2: section selection by timestamp marker, not char-counting nonsense ----
def test_bug2_parse_chunks_and_section():
    transcript = "**[00:00]** สวัสดีครับ\n**[00:12]** เปิด Obsidian\n**[01:30]** จบแล้ว"
    chunks = parse_chunks(transcript)
    assert [c.timestamp for c in chunks] == ["00:00", "00:12", "01:30"]
    assert "Obsidian" in section_for_stem(transcript, "c40-meetup-00.12")
    # index-based fallback
    assert "จบแล้ว" in section_for_stem(transcript, "clip-2")
    # explicit no-match returns empty, never a wrong section
    assert section_for_stem(transcript, "clip-99") == ""


# ---- Bug 4: filtering nulls must NOT skew task attribution ----
def test_bug4_null_verdict_keeps_alignment():
    tasks = [
        Task("s1", "numbers", "1 2 3", "1 2 3"),
        Task("s2", "english", "Obsidian", "ออกซิเจน"),
        Task("s3", "names", "ChaiKlang", "ChaiKlang"),
    ]
    verdicts = [{"score": 10}, None, {"score": 9}]  # middle judge failed
    bound = bind_verdicts(tasks, verdicts)
    # s3's verdict must stay with s3 — NOT slide up to s2
    by_stem = {b.stem: b for b in bound}
    assert by_stem["s3"].verdict == {"score": 9}
    assert by_stem["s2"].verdict is None
    t = tally(bound)
    assert t["english"]["missing"] == 1
    assert t["names"]["score"] == 9


def test_bug4_length_mismatch_is_rejected():
    try:
        bind_verdicts([Task("s1", "d", "a", "a")], [{"score": 1}, {"score": 2}])
        assert False, "should have raised"
    except ValueError:
        pass


# ---- glossary F1 protects high-value tokens ----
def test_glossary_recall_catches_dropped_term():
    g = glossary_f1("open Obsidian now", "open ออกซิเจน now", ["Obsidian"])
    assert g["recall"] == 0.0  # term in ref, missing from hyp


def test_classify_errors_buckets_english_and_numbers():
    r = wer("call John at 555", "call Jane at 556")
    b = classify_errors(r)
    assert b["english"] >= 1 and b["numbers"] >= 1


# ---- scorecard shape matches the brief's manifest schema ----
def test_scorecard_schema():
    card = score_file("hello world 123", "hello word 123", glossary=["hello"], run_at="2026-06-09T00:00:00Z")
    assert set(card) >= {"eval_version", "run_at", "lineage_hash", "scores", "winner_dimensions"}
    assert set(card["scores"]) >= {"wer", "cer", "recall", "glossary_f1", "asr_errors"}
    assert card["lineage_hash"].startswith("sha256:")
