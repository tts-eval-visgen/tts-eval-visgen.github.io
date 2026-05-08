"""Budget=8 comparison for Qwen-Image allocation strategies.

Compares:
- parallel: 8 independent generations
- iterative: 1 stream with 8 visual steps
- fixed_hybrid: 2 streams x 4 visual steps
- adaptive_hybrid: Qwen3.5 + SFT LoRA predicts Ni_Mp

Prompt sampling matches the budget=6 comparison:
  k=1: 15, k=2: 15, k=3: 20, k=4: 20, k=5: 30, k=6: 30, k=7: 30
  Total: 160 prompts
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SWEEP = REPO_ROOT / "tt_eval_main" / "scripts" / "run_budget_sweep_qwen_image.py"
DEFAULT_ADAPTER = REPO_ROOT / "allocation_trainer" / "runs" / "sft_only" / "best_lora"


def main() -> None:
    cmd = [
        sys.executable,
        str(SWEEP),
        "--k-counts",
        "1:15,2:15,3:20,4:20,5:30,6:30,7:30",
        "--budgets",
        "8",
        "--strategies",
        "parallel,iterative,fixed_hybrid,adaptive_hybrid",
        "--prefix",
        "conceptmix_budget8_qwen_sft_b8ga2",
        "--output-root",
        str(REPO_ROOT / "tt_eval_main" / "tt_eval_runs_budget8"),
        "--aggregate-dir",
        str(REPO_ROOT / "tt_eval_main" / "tt_eval_runs_budget8" / "_aggregates"),
        "--allocation-adapter",
        os.environ.get("ALLOCATION_ADAPTER", str(DEFAULT_ADAPTER)),
        "--allocation-sample",
        "--allocation-temperature",
        "0.7",
        "--allocation-top-p",
        "0.9",
        "--allocation-seed",
        "123",
        "--allocation-batch-size",
        "128",
        "--seed",
        "42",
        "--quiet-children",
    ]
    print("[budget8] " + " ".join(cmd), flush=True)
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
