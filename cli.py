#!/usr/bin/env python3
"""
cli.py — `stt-eval` command. Also the logic behind the missing maw verb (Bug 3).

Usage:
    uv run cli.py <reference.txt> <hypothesis.txt> [--glossary g.txt] [--json]
    uv run cli.py --demo
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from eval_lib import score_file, wer, classify_errors, has_pythainlp


def _read(p: str) -> str:
    return Path(p).read_text(encoding="utf-8")


def _scorecard_text(card: dict) -> str:
    s = card["scores"]
    lines = [
        "🎧 STT Eval Scorecard",
        f"   WER         : {s['wer']:.1%}   (recall {s['recall']:.1%})",
        f"   CER         : {s['cer']:.1%}",
        f"   glossary F1 : {s['glossary_f1']:.2f}  ({s['n_ref_words']} ref words)",
        f"   ASR errors  : {s['asr_errors']}  by class {s['error_classes']}",
        f"   best-kept   : {', '.join(card['winner_dimensions'])}",
    ]
    if not has_pythainlp():
        lines.append("   ⚠️  PyThaiNLP not installed — Thai WER is NOT trustworthy (Bug 1).")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Thai-aware STT evaluation")
    ap.add_argument("reference", nargs="?", help="reference transcript file")
    ap.add_argument("hypothesis", nargs="?", help="STT hypothesis file")
    ap.add_argument("--glossary", help="newline-separated must-get terms")
    ap.add_argument("--json", action="store_true", help="emit manifest eval object")
    ap.add_argument("--run-at", default="", help="ISO timestamp to stamp into the manifest")
    ap.add_argument("--demo", action="store_true", help="run the built-in example")
    args = ap.parse_args(argv)

    if args.demo:
        ref = "ผมเป็นออราเคิลตัวกลาง คอยประสานงานให้ทุกคน เปิด Obsidian แล้วจด batch 001"
        hyp = "ผมเป็นออราเคิลตัว กลางคอยประสานงานให้ทุกคน เปิด ออกซิเจน แล้วจด batch หนึ่ง"
        card = score_file(ref, hyp, glossary=["Obsidian", "batch 001"], run_at=args.run_at)
        print(_scorecard_text(card))
        print("\n(demo shows the classic Thai-STT mishear: 'Obsidian' -> 'ออกซิเจน')")
        return 0

    if not args.reference or not args.hypothesis:
        ap.error("need <reference> <hypothesis> (or --demo)")

    glossary = [g.strip() for g in _read(args.glossary).splitlines() if g.strip()] if args.glossary else []
    card = score_file(_read(args.reference), _read(args.hypothesis), glossary=glossary, run_at=args.run_at)

    if args.json:
        print(json.dumps(card, ensure_ascii=False, indent=2))
    else:
        print(_scorecard_text(card))
    return 0


if __name__ == "__main__":
    sys.exit(main())
