"""Same 3 prompts as run_qualitative_3prompts.py but I2I edit denoising = 40 steps.

Output goes to tt_eval_runs_qualitative_edit40 (does not touch tt_eval_runs_qualitative).
T2I generation steps remain 50; sampler_depth milestones unchanged.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPO_ROOT / "tt_eval_main" / "run_tt_eval.py"
OUTPUT_ROOT = REPO_ROOT / "tt_eval_main" / "tt_eval_runs_qualitative_edit40"

EDIT_STEPS = 40
GEN_STEPS = 50

PROMPTS = [
    "Four ducks are standing on the ground, and a tiny pink giraffe is standing in front of them holding a bottle with a ship inside it. Five novels are placed on the ground behind the ducks. The image is in a cartoon style.",
    "A woman sits at a table, typing on a red laptop. A black chicken with a glass-like texture stands next to her. A large spider hangs from the ceiling above them. The image has an impressionist style.",
    "In a watercolor painting, there is a tiny broccoli, one sushi roll, a red pizza, and four cactuses. Additionally, there is a large carrot.",
]

ALL_STRATEGIES = ("sampler_depth", "parallel_sampling", "hybrid_breadth_depth", "step_by_step")

GPT_VLM_ARGS = [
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


def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip()).strip("_")
    return slug[:max_len] or "prompt"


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
        "--t2i-base-url", "http://127.0.0.1:8018",
        "--i2i-base-url", "http://127.0.0.1:8019",
    ] + GPT_VLM_ARGS + extra_args
    print(f"  [{strategy}] CMD: {' '.join(cmd[:8])}...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    if result.returncode != 0:
        print(f"  FAILED (rc={result.returncode}): {result.stderr[-800:]}", flush=True)
    else:
        for line in result.stdout.strip().split("\n")[-5:]:
            if any(k in line for k in ("best_strategy", "best_final_score", "summary_path", "final_score")):
                print(f"  {line}", flush=True)
    return result.returncode


def main():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    print(f"[qual edit40] output: {OUTPUT_ROOT}")
    print(f"[qual edit40] edit-steps={EDIT_STEPS}, generation-steps={GEN_STEPS}")
    started = time.time()

    for pi, prompt in enumerate(PROMPTS):
        ts = time.strftime("%Y%m%d_%H%M%S")
        run_name = f"qual_edit40_p{pi}_{ts}_{slugify(prompt)}"

        existing = list(OUTPUT_ROOT.glob(f"qual_edit40_p{pi}_*/summary.json"))
        if existing:
            run_dir = sorted(existing)[-1].parent
            run_name = run_dir.name
            done = [s for s in ALL_STRATEGIES
                    if (run_dir / "strategies" / s / "strategy_summary.json").exists()]
            missing = [s for s in ALL_STRATEGIES if s not in done]
            if not missing:
                print(f"\n[prompt {pi}] All strategies done, skipping: {prompt[:60]}")
                continue
            print(f"\n[prompt {pi}] Resuming {run_name}, missing={missing}")
        else:
            missing = list(ALL_STRATEGIES)
            print(f"\n[prompt {pi}] Starting: {prompt[:80]}")

        for strategy in missing:
            extra = []
            if strategy == "sampler_depth":
                extra = ["--sampler-depth-steps", "200", "--generation-steps", str(GEN_STEPS)]
                print(f"  [sampler_depth] 200 T2I steps (same as baseline)")
            elif strategy == "parallel_sampling":
                extra = ["--num-parallel", "6", "--generation-steps", str(GEN_STEPS)]
                print(f"  [parallel_sampling] 6 candidates")
            elif strategy == "hybrid_breadth_depth":
                extra = [
                    "--hybrid-parallel", "2",
                    "--hybrid-refine-steps", "2",
                    "--generation-steps", str(GEN_STEPS),
                    "--edit-steps", str(EDIT_STEPS),
                ]
                print(f"  [hybrid_breadth_depth] refine with edit-steps={EDIT_STEPS}")
            elif strategy == "step_by_step":
                extra = [
                    "--max-plan-steps", "6",
                    "--generation-steps", str(GEN_STEPS),
                    "--edit-steps", str(EDIT_STEPS),
                ]
                print(f"  [step_by_step] edits with edit-steps={EDIT_STEPS}")

            rc = run_prompt(prompt, run_name, strategy, extra)
            status = "OK" if rc == 0 else "FAIL"
            print(f"  [{strategy}] {status}", flush=True)
            time.sleep(3)

    elapsed = time.time() - started
    print(f"\nDone in {elapsed/60:.1f} min")


if __name__ == "__main__":
    main()
