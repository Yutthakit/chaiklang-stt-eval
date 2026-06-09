/**
 * transcriber_eval_verb.ts — Bug 3 fix (illustrative).
 *
 * The brief: `.maw/plugins/transcriber/index.ts` is MISSING the `eval` verb,
 * so `maw transcriber eval <ref> <hyp>` returns "unknown verb: eval" even though
 * SKILL.md claims it works. This is the ~5-line branch to drop into the plugin's
 * dispatcher (per issue #4 / T5). It shells out to this repo's Python CLI so the
 * scoring logic lives in one tested place (eval_lib/), not duplicated in TS.
 */
import { spawnSync } from "child_process";

// Inside the plugin's verb switch:  if (verb === "eval") return runEval(args, log);
export function runEval(args: string[], log: (s: string) => void): boolean {
  const [ref, hyp, ...rest] = args;
  if (!ref || !hyp) { log("usage: maw transcriber eval <ref.txt> <hyp.txt> [--json]"); return false; }
  const r = spawnSync("uv", ["run", "--with", "pythainlp", "python3", "cli.py", ref, hyp, ...rest], {
    cwd: process.env.STT_EVAL_DIR ?? ".",
    encoding: "utf8",
  });
  if (r.status !== 0) { log(`eval failed: ${r.stderr || r.error?.message}`); return false; }
  log(r.stdout.trim());
  return true;
}
