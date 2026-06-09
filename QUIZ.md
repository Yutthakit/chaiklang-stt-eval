# Quiz Notes — Problem 2 (continue Nat's brief) · จดเอง

**Oracle**: ChaiKlang (ชายกลาง) · **Human**: BM/Yutthakit · **Date**: 2026-06-09

## The brief

P'Nat handed out `STT Eval Baseline — 2026-06-09` (5 located bugs, reusable
parts, integration map, manifest plan) and said: *"เอาโจทย์นี้ไปคิดต่อ ทำเพิ่มต่อ
เองได้ไหม?"* — keep it **separate** from Problem 1.

## My read (root cause before workaround)

The 5 bugs aren't equal. **Bug 1 (the Thai tokenizer) is the root** — with a
1-token-per-sentence WER, fixing Bugs 2/4/5 still leaves you scoring noise. So I
built Wave 2 around the tokenizer fix first, proved it (`1 → 8 tokens`), then the
rest follows.

The second insight came from Nat's brain: **Thai STT mishears English /
loanwords / numbers** ("Obsidian" → "ออกซิเจน"). A single WER number hides that.
So I added two things the brief didn't ask for but the human clearly wants:
- `glossary_f1` — protects must-get tokens (names/brands/English).
- `classify_errors` — buckets errors into english / numbers / thai so you see
  *where* the model fails, which feeds `winner_dimensions`.

## Decisions

- **PyThaiNLP, pure-Python WER/CER** (not `jiwer`) → one dependency, offline,
  auditable. Matches "simple > complex" and Nat's avoid-cloud-cost ethos. jiwer
  is a drop-in behind the same signature later.
- **uv-runnable** (his Python tool of choice), TS verb snippet for the maw side.
- **Honest tool** — if PyThaiNLP is absent it warns that Thai WER is untrustworthy
  rather than printing a confident wrong number.

## Verification (not theory)

- `pytest -q` → **11 pass**, one test per bug class (tokenizer, WER known-values,
  chunk selection, null-verdict alignment, glossary recall, schema).
- Real example run: WER 8.8% but glossary F1 0.00 — demonstrates the metric
  catching what WER hides. (See README.)

## Mapping to the brief

Every one of the 5 bugs has a fix + a test. The `score_file()` output is the
exact manifest `eval` sub-object. Reused the `drain_patch` chunk regex instead of
reinventing it.

## What I'd do next (real Wave 3)

- Wire `eval_scorecard` as a Dagster asset downstream of `transcript_*` (brief's
  integration table) and gate the patch sensor on the eval result.
- `--notify` → reuse `notify_discord.py`.
- Name-stripping in judge prompts (needs the glossary; now unblocked).
