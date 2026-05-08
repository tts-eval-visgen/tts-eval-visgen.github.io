"""Random sample from dataset (k=5,6,7), full budget-6 eval with local Qwen3-VL + image proxies.

Same stack as run_qualitative_3prompts_edit40_local_vlm.py:
  VLM http://127.0.0.1:8023/v1, T2I proxy 5021, I2I proxy 5022, edit-steps=40, gen-steps=50.

Output: tt_eval_runs_qualitative_k567_sample/

Resume: skips runs where all four strategies have strategy_summary.json.

Usage:
  python run_qualitative_sample_k567.py --n-per-k 2 --seed 42
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
JSON_DIR = REPO_ROOT
RUNNER = REPO_ROOT / "tt_eval_main" / "run_tt_eval.py"
OUTPUT_ROOT = REPO_ROOT / "tt_eval_main" / "tt_eval_runs_qualitative_k567_sample"

VLM_BASE = "http://127.0.0.1:8023/v1"
T2I_PROXY = "http://127.0.0.1:5021"
I2I_PROXY = "http://127.0.0.1:5022"
QWEN_VL_MODEL = "Qwen/Qwen3-VL-30B-A3B-Instruct"

EDIT_STEPS = 40
GEN_STEPS = 50

ALL_STRATEGIES = ("sampler_depth", "parallel_sampling", "hybrid_breadth_depth", "step_by_step")

LOCAL_VLM_ARGS = [
    "--llm-provider", "local_openai",
    "--llm-model", QWEN_VL_MODEL,
    "--llm-base-url", VLM_BASE,
    "--question-provider", "local_openai",
    "--question-model", QWEN_VL_MODEL,
    "--question-base-url", VLM_BASE,
    "--planner-provider", "local_openai",
    "--planner-model", QWEN_VL_MODEL,
    "--planner-base-url", VLM_BASE,
    "--tt-verifier-provider", "local_openai",
    "--tt-verifier-model", QWEN_VL_MODEL,
    "--tt-verifier-base-url", VLM_BASE,
    "--feedback-provider", "local_openai",
    "--feedback-model", QWEN_VL_MODEL,
    "--feedback-base-url", VLM_BASE,
    "--final-verifier-provider", "local_openai",
    "--final-verifier-model", QWEN_VL_MODEL,
    "--final-verifier-base-url", VLM_BASE,
]


def slugify(text: str, max_len: int = 35) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip()).strip("_")
    return slug[:max_len] or "prompt"


def load_prompts_k(k: int) -> list[dict]:
    path = JSON_DIR / f"300_sentences_k={k}.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    clean = []
    for r in rows:
        questions = [q.strip() for q in r.get("question", []) if q and q.strip()]
        if len(questions) >= k:
            clean.append(r)
    return clean


def find_latest_run_for_k_idx(output_root: Path, k: int, idx: int) -> Path | None:
    dirs = sorted(
        [p for p in output_root.glob(f"qual_k567_k{k}_i{idx}_*") if p.is_dir()],
        key=lambda p: p.name,
    )
    return dirs[-1] if dirs else None


def run_prompt(prompt_text: str, run_name: str, strategy: str, extra_args: list[str]) -> int:
    cmd = [
        sys.executable, str(RUNNER),
        "--prompt", prompt_text,
        "--run-name", run_name,
        "--output-root", str(OUTPUT_ROOT),
        "--strategies", strategy,
        "--wait-for-servers",
        "--wait-timeout-sec", "120",
        "--size", "512x512",
        "--seed", "42",
        "--true-cfg-scale", "5.0",
        "--timeout", "3600",
        "--t2i-base-url", T2I_PROXY,
        "--i2i-base-url", I2I_PROXY,
    ] + LOCAL_VLM_ARGS + extra_args
    print(f"  [{strategy}] ...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    if result.returncode != 0:
        print(f"  FAILED (rc={result.returncode}): {result.stderr[-600:]}", flush=True)
    else:
        for line in result.stdout.strip().split("\n")[-5:]:
            if any(x in line for x in ("best_final_score", "best_strategy", "summary_path")):
                print(f"  {line}", flush=True)
    return result.returncode


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-k", type=int, default=2, help="Random prompts to sample from each of k=5,6,7")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = __import__("random").Random(args.seed)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    jobs: list[tuple[int, dict]] = []
    for k in (5, 6, 7):
        pool = load_prompts_k(k)
        n = min(args.n_per_k, len(pool))
        sampled = rng.sample(pool, n) if n < len(pool) else pool
        for row in sampled:
            jobs.append((k, row))

    print(f"[k567 sample] output: {OUTPUT_ROOT}")
    print(f"[k567 sample] seed={args.seed} n_per_k={args.n_per_k} -> {len(jobs)} prompts")
    print(f"[k567 sample] VLM={VLM_BASE} T2I={T2I_PROXY} I2I={I2I_PROXY} edit={EDIT_STEPS} gen={GEN_STEPS}")
    started = time.time()

    for k, row in jobs:
        prompt = row["sentence"]
        idx = row.get("index", -1)
        ts = time.strftime("%Y%m%d_%H%M%S")
        run_name = f"qual_k567_k{k}_i{idx}_{ts}_{slugify(prompt)}"

        latest = find_latest_run_for_k_idx(OUTPUT_ROOT, k, idx)
        if latest is not None:
            done = [s for s in ALL_STRATEGIES
                    if (latest / "strategies" / s / "strategy_summary.json").exists()]
            missing = [s for s in ALL_STRATEGIES if s not in done]
            if not missing:
                print(f"\n[k={k} idx={idx}] already complete, skip: {prompt[:60]}...")
                continue
            run_name = latest.name
            print(f"\n[k={k} idx={idx}] resume {run_name} missing={missing}")
        else:
            missing = list(ALL_STRATEGIES)
            print(f"\n[k={k} idx={idx}] {prompt[:90]}...")

        for strategy in missing:
            extra: list[str] = []
            if strategy == "sampler_depth":
                extra = ["--sampler-depth-steps", "200", "--generation-steps", str(GEN_STEPS)]
            elif strategy == "parallel_sampling":
                extra = ["--num-parallel", "6", "--generation-steps", str(GEN_STEPS)]
            elif strategy == "hybrid_breadth_depth":
                extra = [
                    "--hybrid-parallel", "2",
                    "--hybrid-refine-steps", "2",
                    "--generation-steps", str(GEN_STEPS),
                    "--edit-steps", str(EDIT_STEPS),
                ]
            elif strategy == "step_by_step":
                extra = [
                    "--max-plan-steps", "6",
                    "--generation-steps", str(GEN_STEPS),
                    "--edit-steps", str(EDIT_STEPS),
                ]

            rc = run_prompt(prompt, run_name, strategy, extra)
            print(f"  [{strategy}] {'OK' if rc == 0 else 'FAIL'}", flush=True)
            time.sleep(2)

    print(f"\nDone in {(time.time() - started) / 60:.1f} min")


if __name__ == "__main__":
    main()
