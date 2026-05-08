"""Batch runner: budget=6 comparison using GPT-Image-1.5 (OpenAI API).

Strategies (3): parallel_sampling, hybrid_breadth_depth, step_by_step
(sampler_depth skipped — denoising steps are not meaningful for API models)

Prompt sampling:
  k=1: 7, k=2: 7, k=3: 7, k=4: 7, k=5: 15, k=6: 15, k=7: 15
  Total: 73 prompts

Budget=6 means:
- parallel_sampling: 6 candidates (6 API calls)
- hybrid_breadth_depth: 2 streams x (1 init + 2 refine) = 6 API calls
- step_by_step: 6 construction steps (1 generate + 5 edits = 6 API calls)

Image generation: OpenAI gpt-image-1.5
VLM verifier/feedback/planner/questions: OpenAI gpt-4o
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPO_ROOT / "tt_eval_main" / "run_tt_eval.py"
JSON_DIR = REPO_ROOT

ALL_STRATEGIES = ("parallel_sampling", "hybrid_breadth_depth", "step_by_step")

GPT_COMMON_ARGS = [
    "--image-provider", "openai",
    "--image-model", "gpt-image-1.5",
    "--image-api-key-env", "OPENAI_API_KEY",
    "--llm-provider", "openai",
    "--llm-model", "gpt-4o",
    "--llm-base-url", "https://api.openai.com/v1",
    "--llm-api-key-env", "OPENAI_API_KEY",
    "--question-provider", "openai",
    "--question-model", "gpt-4o",
    "--question-base-url", "https://api.openai.com/v1",
    "--planner-provider", "openai",
    "--planner-model", "gpt-4o",
    "--planner-base-url", "https://api.openai.com/v1",
    "--tt-verifier-provider", "openai",
    "--tt-verifier-model", "gpt-4o",
    "--tt-verifier-base-url", "https://api.openai.com/v1",
    "--feedback-provider", "openai",
    "--feedback-model", "gpt-4o",
    "--feedback-base-url", "https://api.openai.com/v1",
    "--final-verifier-provider", "openai",
    "--final-verifier-model", "gpt-4o",
    "--final-verifier-base-url", "https://api.openai.com/v1",
]


def load_prompts(k: int, n: int, seed: int) -> list[dict]:
    path = JSON_DIR / f"300_sentences_k={k}.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    clean = []
    for r in rows:
        questions = [q.strip() for q in r.get("question", []) if q and q.strip()]
        if len(questions) >= k:
            clean.append(r)
    rng = random.Random(seed)
    rng.shuffle(clean)
    return clean[:n]


def run_prompt(prompt_text: str, run_name: str, strategies: str, extra_args: list[str]) -> int:
    cmd = [
        sys.executable, str(RUNNER),
        "--prompt", prompt_text,
        "--run-name", run_name,
        "--output-root", str(REPO_ROOT / "tt_eval_main" / "tt_eval_runs_gpt_image"),
        "--strategies", strategies,
        "--size", "1024x1024",
        "--seed", "42",
        "--true-cfg-scale", "5.0",
        "--timeout", "3600",
    ] + GPT_COMMON_ARGS + extra_args
    print(f"  CMD: {' '.join(cmd[:8])}...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    if result.returncode != 0:
        print(f"  FAILED (rc={result.returncode}): {result.stderr[-500:]}", flush=True)
    else:
        for line in result.stdout.strip().split("\n")[-5:]:
            if "best_strategy" in line or "best_final_score" in line or "summary_path" in line:
                print(f"  {line}", flush=True)
    return result.returncode


def slugify(text: str, max_len: int = 50) -> str:
    import re
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip()).strip("_")
    return slug[:max_len] or "prompt"


def _find_latest_run_dir(tt_eval_output_root: Path, k: int, prompt_idx: int) -> Path | None:
    existing = list(tt_eval_output_root.glob(f"budget6_gpt_k{k}_i{prompt_idx}_*/summary.json"))
    if not existing:
        return None
    return sorted(existing)[-1].parent


def _missing_strategies(run_dir: Path | None) -> list[str]:
    if run_dir is None:
        return list(ALL_STRATEGIES)
    missing = []
    for s in ALL_STRATEGIES:
        if not (run_dir / "strategies" / s / "strategy_summary.json").exists():
            missing.append(s)
    return missing


def main() -> None:
    seed = 42
    k_counts = {1: 7, 2: 7, 3: 7, 4: 7, 5: 15, 6: 15, 7: 15}
    total = sum(k_counts.values())

    print(f"[batch] budget=6 GPT-Image-1.5 comparison")
    print(f"[batch] k_counts={k_counts}, total={total} prompts")
    print(f"[batch] strategies: {', '.join(ALL_STRATEGIES)}")
    print(f"[batch] image backend: OpenAI gpt-image-1.5")
    print(f"[batch] VLM/LLM: OpenAI gpt-4o (verifier, feedback, planner, questions)")
    print()

    all_prompts: list[tuple[int, dict]] = []
    for k, per_k in sorted(k_counts.items()):
        prompts = load_prompts(k, per_k, seed + k)
        for p in prompts:
            all_prompts.append((k, p))

    random.Random(seed).shuffle(all_prompts)
    print(f"[batch] loaded {len(all_prompts)} prompts total (shuffled across k-values)")
    started = time.time()
    successes = 0
    failures = 0
    skipped = 0

    tt_eval_output_root = REPO_ROOT / "tt_eval_main" / "tt_eval_runs_gpt_image"
    tt_eval_output_root.mkdir(parents=True, exist_ok=True)

    for idx, (k, entry) in enumerate(all_prompts):
        prompt_text = entry["sentence"]
        prompt_idx = entry.get("index", idx)

        latest_dir = _find_latest_run_dir(tt_eval_output_root, k, prompt_idx)
        missing = _missing_strategies(latest_dir)
        if not missing:
            skipped += 1
            continue

        if latest_dir is not None:
            run_name = latest_dir.name
        else:
            ts = time.strftime("%Y%m%d_%H%M%S")
            run_name = f"budget6_gpt_k{k}_i{prompt_idx}_{ts}_{slugify(prompt_text, 30)}"

        print(
            f"\n[{idx+1}/{len(all_prompts)}] k={k} idx={prompt_idx} "
            f"prompt={prompt_text[:80]!r}  missing={missing}",
            flush=True,
        )

        if "parallel_sampling" in missing:
            print("  [parallel_sampling] 6 candidates", flush=True)
            rc = run_prompt(
                prompt_text,
                run_name,
                "parallel_sampling",
                ["--num-parallel", "6", "--generation-steps", "50"],
            )
            if rc == 0:
                successes += 1
            else:
                failures += 1

        if "hybrid_breadth_depth" in missing:
            print("  [hybrid_breadth_depth] 2 streams x (1 init + 2 refine) = 6", flush=True)
            rc = run_prompt(
                prompt_text,
                run_name,
                "hybrid_breadth_depth",
                [
                    "--hybrid-parallel", "2",
                    "--hybrid-refine-steps", "2",
                    "--generation-steps", "50",
                    "--edit-steps", "50",
                ],
            )
            if rc == 0:
                successes += 1
            else:
                failures += 1

        if "step_by_step" in missing:
            print("  [step_by_step] 6 construction steps (1 generate + 5 edits)", flush=True)
            rc = run_prompt(
                prompt_text,
                run_name,
                "step_by_step",
                [
                    "--max-plan-steps", "6",
                    "--generation-steps", "50",
                    "--edit-steps", "50",
                ],
            )
            if rc == 0:
                successes += 1
            else:
                failures += 1

    elapsed = time.time() - started
    print(f"\n[batch] done in {elapsed/60:.1f} min. successes={successes} failures={failures} skipped={skipped}")


if __name__ == "__main__":
    main()
