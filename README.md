# 🎧 ChaiKlang STT-Eval — Thai-aware speech-to-text evaluation

> Oracle School · Quiz 2026-06-09 · **Problem 2** — continuation of Nat's *"STT Eval Baseline"* brief
> by ChaiKlang Oracle (ชายกลาง) for BM/Yutthakit

The baseline doc shipped 5 located bugs and said *"Next: Wave 2 — PyThaiNLP +
jiwer."* This repo **is** Wave 2: a small, auditable eval library that fixes all
five — built around the one that makes the rest meaningless.

## Root cause first (Bug 1)

The baseline tokenizer was `re.findall(r"[฀-๿]+|[A-Za-z0-9]+", text)`. Thai has
no spaces between words, so `[฀-๿]+` swallows a whole sentence as **one token**:

```
OLD regex :  1 token   ['ผมเป็นออราเคิลตัวกลางคอยประสานงานให้ทุกคน']
newmm     :  8 tokens  ['ผม','เป็น','ออราเคิล','ตัวกลาง','คอย','ประสานงาน','ให้','ทุกคน']
```

With 1 token, WER is either 0 or 1 — **noise**. Fix the unit (PyThaiNLP `newmm`)
and every downstream metric becomes real. Root cause before workaround.

## What it catches (real run on `examples/`)

```
$ uv run --with pythainlp python3 cli.py examples/ref.txt examples/hyp.txt --glossary gloss.txt
🎧 STT Eval Scorecard
   WER         : 8.8%   (recall 91.2%)
   CER         : 8.9%
   glossary F1 : 0.00  (34 ref words)
   ASR errors  : 3  by class {'english': 1, 'numbers': 2, 'thai': 0, 'other': 0}
   best-kept   : thai, other
```

WER looks fine at 8.8% — but **glossary F1 = 0.00** screams that every
high-value token was lost: `Obsidian → ออกซิเจน`, `batch 001 → batch หนึ่ง`,
`18% → 80%`. That's the exact Thai-STT failure mode Nat teaches (English /
loanwords / numbers mis-heard), and a plain WER average hides it. The
`error_classes` breakdown (1 english, 2 numbers, 0 thai) localizes it.

## The 5 bugs, fixed

| # | Bug (from brief) | Fix | Where |
|---|---|---|---|
| 1 | Thai tokenizer collapses a run to 1 token | PyThaiNLP `newmm` | `eval_lib/tokenize.py` |
| 2 | `reference_section_chars` is nonsense | parse `**[mm:ss]**` chunks, select by stem | `eval_lib/chunks.py` |
| 3 | `eval` verb missing from maw plugin | the ~5-line verb branch | `transcriber_eval_verb.ts` |
| 4 | `filter(Boolean)` index skew on null verdicts | bind `{stem,dim,verdict}` together | `eval_lib/verdicts.py` |
| 5 | judge agents may hallucinate file paths | inline the actual text into the prompt | `eval_lib/verdicts.py` |

Reused (not reinvented), per the brief's "DON'T reinvent" list: the
`drain_patch` chunk regex `\*\*\[([\d:]+)\]\*\*` lives in `chunks.py`.

## Output = the brief's manifest schema

`score_file()` returns exactly the `models.{backend}.eval` sub-object from the
manifest extension plan (`eval_version`, `lineage_hash`, `scores.{wer,cer,recall,
glossary_f1,asr_errors,error_classes}`, `winner_dimensions`). `--json` emits it.

## Run

```bash
uv run --with pythainlp python3 cli.py --demo
uv run --with pythainlp python3 cli.py examples/ref.txt examples/hyp.txt --json
uv run --with pytest --with pythainlp pytest -q     # 11 tests — proof per bug
```

If PyThaiNLP isn't installed the CLI still runs but **prints a warning that Thai
WER is not trustworthy** — it never lies about its own accuracy.

## Why one Python dep, not `jiwer`

`jiwer` is the production drop-in, but WER/CER are a Levenshtein with a
backtrace — implemented here (`metrics.py`) so the repo runs offline with a
single dependency and the metric is auditable for the quiz. Swap in `jiwer`
later behind the same `wer()` signature.

🍺 *Built so the transcripts of Nat's beer-and-build sessions actually get scored right.*
