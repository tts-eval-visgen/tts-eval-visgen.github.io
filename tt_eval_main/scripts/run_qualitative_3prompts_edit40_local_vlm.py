"""3 qualitative prompts: Qwen-Image (proxy) + Qwen-Image-Edit (proxy) + local Qwen3-VL.

Endpoints (user-specified):
  Qwen3-VL:      http://127.0.0.1:8023/v1  (GPU 6)
  Qwen-Image T2I proxy:  http://127.0.0.1:5021  (vLLM 8021 on GPU 7)
  Qwen-Image-Edit I2I:   http://127.0.0.1:5022  (vLLM 8022 on GPU 0)

I2I edit denoising: 40 steps. T2I generation: 50 steps. Budget=6, size 512x512.

Output: tt_eval_runs_qualitative_edit40_local (does not overwrite GPT-based edit40 runs).
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPO_ROOT / "tt_eval_main" / "run_tt_eval.py"
OUTPUT_ROOT = REPO_ROOT / "tt_eval_main" / "tt_eval_runs_qualitative_edit40_local"

VLM_BASE = "http://127.0.0.1:8023/v1"
T2I_PROXY = "http://127.0.0.1:5021"
I2I_PROXY = "http://127.0.0.1:5022"
QWEN_VL_MODEL = "Qwen/Qwen3-VL-30B-A3B-Instruct"

EDIT_STEPS = 40
GEN_STEPS = 50

PROMPTS = [
    "Four ducks are standing on the ground, and a tiny pink giraffe is standing in front of them holding a bottle with a ship inside it. Five novels are placed on the ground behind the ducks. The image is in a cartoon style.",
    "A woman sits at a table, typing on a red laptop. A black chicken with a glass-like texture stands next to her. A large spider hangs from the ceiling above them. The image has an impressionist style.",
    "In a watercolor painting, there is a tiny broccoli, one sushi roll, a red pizza, and four cactuses. Additionally, there is a large carrot.",
]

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
        "--t2i-base-url", T2I_PROXY,
        "--i2i-base-url", I2I_PROXY,
    ] + LOCAL_VLM_ARGS + extra_args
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
    print(f"[qual edit40 local] output: {OUTPUT_ROOT}")
    print(f"[qual edit40 local] VLM={VLM_BASE}  T2I={T2I_PROXY}  I2I={I2I_PROXY}")
    print(f"[qual edit40 local] edit-steps={EDIT_STEPS}, generation-steps={GEN_STEPS}")
    started = time.time()

    for pi, prompt in enumerate(PROMPTS):
        ts = time.strftime("%Y%m%d_%H%M%S")
        run_name = f"qual_edit40loc_p{pi}_{ts}_{slugify(prompt)}"

        existing = list(OUTPUT_ROOT.glob(f"qual_edit40loc_p{pi}_*/summary.json"))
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
                print(f"  [sampler_depth] 200-step T2I")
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
                print(f"  [hybrid_breadth_depth] edit-steps={EDIT_STEPS}")
            elif strategy == "step_by_step":
                extra = [
                    "--max-plan-steps", "6",
                    "--generation-steps", str(GEN_STEPS),
                    "--edit-steps", str(EDIT_STEPS),
                ]
                print(f"  [step_by_step] edit-steps={EDIT_STEPS}")

            rc = run_prompt(prompt, run_name, strategy, extra)
            print(f"  [{strategy}] {'OK' if rc == 0 else 'FAIL'}", flush=True)
            time.sleep(3)

    print(f"\nDone in {(time.time() - started) / 60:.1f} min")


if __name__ == "__main__":
    main()
