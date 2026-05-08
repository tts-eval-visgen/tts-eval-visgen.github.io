#!/usr/bin/env bash
# Live-monitor allocation experiments. Ctrl-C to exit.
set -u
ROOT="${ROOT:-$(cd "$(dirname "$0")" && pwd)}"   # allocation_trainer/
cd "$ROOT"

RUNS_DIR="${RUNS_DIR:-runs}"
INTERVAL="${INTERVAL:-15}"
ENV_NAME="${ENV_NAME:-allocation_trainer}"
ENV_ROOT="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}"
PYTHON="${PYTHON:-$ENV_ROOT/envs/$ENV_NAME/bin/python}"
if [[ ! -x "$PYTHON" ]]; then
  PYTHON=python3
fi

RUNS=(
  "$RUNS_DIR/sft_only"
  "$RUNS_DIR/rl_only"
  "$RUNS_DIR/sft_cold_then_rl/sft_warmup"
  "$RUNS_DIR/sft_cold_then_rl/rl"
  "$RUNS_DIR/sft_signal_only"
)

show_latest_val() {
  local f="$1/val_metrics.jsonl"
  if [[ -f "$f" ]]; then
    "$PYTHON" - "$f" <<'PY'
import json, sys
p = sys.argv[1]
lines = open(p).read().strip().splitlines()
if not lines:
    print("  (no val metrics yet)")
    sys.exit()
last = json.loads(lines[-1])
keys = [
    "global_step",
    "val_exact_match",
    "val_tied_best_acc",
    "val_env_tied_best_acc",
    "val_budget_valid",
    "val_mean_reward",
    "val_env_mean_reward",
]
print("  last val:", {k: last.get(k) for k in keys})
extras = {k: last[k] for k in last if k.startswith("val_exact_B") or k.startswith("val_reward_B")}
if extras:
    print("  per-B   :", extras)
PY
  else
    echo "  (no val metrics yet)"
  fi
}

while true; do
  clear 2>/dev/null || printf '\n\n\n'
  date
  nvidia-smi --query-gpu=index,utilization.gpu,memory.used,memory.total \
    --format=csv,noheader 2>/dev/null | head -8
  echo
  for r in "${RUNS[@]}"; do
    echo "============================================================"
    echo "RUN: $r"
    if [[ -f "$r/train.log" ]]; then
      echo "--- train.log (tail) ---"
      tail -n 6 "$r/train.log"
    else
      echo "  (no train.log yet)"
    fi
    echo "--- val metrics ---"
    show_latest_val "$r"
    echo
  done
  sleep "$INTERVAL"
done
