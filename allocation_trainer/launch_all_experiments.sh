#!/usr/bin/env bash
# Launch allocation-training experiments in parallel.
#
# Storage layout:
#   Run artifacts (checkpoints, LoRA, logs) live at
#     $RUNS_ROOT   (default: allocation_trainer/runs_out)
#   Symlinked from  allocation_trainer/runs -> $RUNS_ROOT  so relative paths
#   like runs/sft_only/train.log keep working.
#
# Usage (from submission/allocation_trainer):
#   bash launch_all_experiments.sh
#
# Env knobs (optional):
#   GPU_SFT=4  GPU_RL=5  GPU_S2R=6  GPU_SIGNAL=7
#   SFT_EPOCHS=3  RL_EPOCHS=3  S2R_SFT_EPOCHS=2  S2R_RL_EPOCHS=2
#   RUN_SIGNAL=1  SFT_SIGNAL_EPOCHS=3
#   SFT_BATCH=16  SFT_GRAD_ACCUM=1
#   RL_BATCH=16   RL_GRAD_ACCUM=1   NUM_GENERATIONS=8
#   VAL_EVAL_ROWS=0  VAL_BATCH_SIZE=64  # full validation at every eval; >0 caps rows
#   GRADIENT_CHECKPOINTING=none  # use "unsloth" on memory-constrained GPUs
#   MODEL=unsloth/Qwen3.5-2B
#   RUNS_ROOT=/path/to/allocation_runs
#   FALLBACK_RUNS_ROOT=/path/to/fallback_allocation_runs

set -euo pipefail

ROOT="${ROOT:-$(cd "$(dirname "$0")" && pwd)}"   # allocation_trainer/
cd "$ROOT"

ENV_NAME="${ENV_NAME:-allocation_trainer}"
ENV_ROOT="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}"
ENV_BIN="$ENV_ROOT/envs/$ENV_NAME/bin"

if [[ ! -x "$ENV_BIN/python" ]]; then
  echo "[env] $ENV_NAME not found at $ENV_BIN. Creating it now..."
  bash "$ROOT/setup_env.sh"
fi

export PATH="$ENV_BIN:$PATH"
echo "[env] using $ENV_BIN/python ($($ENV_BIN/python --version))"

MODEL="${MODEL:-unsloth/Qwen3.5-2B}"
RUNS_ROOT="${RUNS_ROOT:-$ROOT/runs_out}"
FALLBACK_RUNS_ROOT="${FALLBACK_RUNS_ROOT:-$ROOT/runs_out_fallback}"
MIN_FREE_GB="${MIN_FREE_GB:-20}"

GPU_SFT="${GPU_SFT:-4}"
GPU_RL="${GPU_RL:-5}"
GPU_S2R="${GPU_S2R:-6}"
GPU_SIGNAL="${GPU_SIGNAL:-7}"

SFT_EPOCHS="${SFT_EPOCHS:-3}"
RL_EPOCHS="${RL_EPOCHS:-3}"
S2R_SFT_EPOCHS="${S2R_SFT_EPOCHS:-2}"
S2R_RL_EPOCHS="${S2R_RL_EPOCHS:-2}"
SFT_SIGNAL_EPOCHS="${SFT_SIGNAL_EPOCHS:-$SFT_EPOCHS}"
RUN_SIGNAL="${RUN_SIGNAL:-1}"
PREP_BALANCE="${PREP_BALANCE:-upsample}"
RL_BALANCE="${RL_BALANCE:-same}"
GRADIENT_CHECKPOINTING="${GRADIENT_CHECKPOINTING:-none}"
VAL_EVAL_ROWS="${VAL_EVAL_ROWS:-0}"
VAL_BATCH_SIZE="${VAL_BATCH_SIZE:-64}"

SFT_BATCH="${SFT_BATCH:-8}"
SFT_GRAD_ACCUM="${SFT_GRAD_ACCUM:-2}"
RL_BATCH="${RL_BATCH:-8}"
RL_GRAD_ACCUM="${RL_GRAD_ACCUM:-2}"
NUM_GENERATIONS="${NUM_GENERATIONS:-8}"

S2R_SFT_BATCH="${S2R_SFT_BATCH:-$SFT_BATCH}"
S2R_SFT_GRAD_ACCUM="${S2R_SFT_GRAD_ACCUM:-$SFT_GRAD_ACCUM}"
S2R_RL_BATCH="${S2R_RL_BATCH:-$RL_BATCH}"
S2R_RL_GRAD_ACCUM="${S2R_RL_GRAD_ACCUM:-$RL_GRAD_ACCUM}"
S2R_NUM_GENERATIONS="${S2R_NUM_GENERATIONS:-$NUM_GENERATIONS}"
SIGNAL_BATCH="${SIGNAL_BATCH:-$SFT_BATCH}"
SIGNAL_GRAD_ACCUM="${SIGNAL_GRAD_ACCUM:-$SFT_GRAD_ACCUM}"

if (( RL_BATCH % NUM_GENERATIONS != 0 )); then
  echo "[config] RL_BATCH=$RL_BATCH must be divisible by NUM_GENERATIONS=$NUM_GENERATIONS" >&2
  exit 1
fi
if (( S2R_RL_BATCH % S2R_NUM_GENERATIONS != 0 )); then
  echo "[config] S2R_RL_BATCH=$S2R_RL_BATCH must be divisible by S2R_NUM_GENERATIONS=$S2R_NUM_GENERATIONS" >&2
  exit 1
fi

# -----------------------------------------------------------------------------
# Pick a storage location with enough free space.
pick_runs_root() {
  local primary="$1"
  local fallback="$2"
  local min_gb="$3"
  mkdir -p "$primary" 2>/dev/null || true
  if [[ -d "$primary" ]]; then
    local avail_gb
    avail_gb=$(df -BG --output=avail "$primary" 2>/dev/null | tail -n 1 | tr -dc '0-9')
    avail_gb=${avail_gb:-0}
    if [[ "$avail_gb" -ge "$min_gb" ]]; then
      echo "$primary"
      return 0
    fi
    echo "[storage] $primary only has ${avail_gb}GB free (< ${min_gb}GB); falling back" >&2
  fi
  mkdir -p "$fallback"
  echo "$fallback"
}

RUNS_ROOT=$(pick_runs_root "$RUNS_ROOT" "$FALLBACK_RUNS_ROOT" "$MIN_FREE_GB")
echo "[storage] RUNS_ROOT=$RUNS_ROOT"

# Symlink allocation_trainer/runs -> RUNS_ROOT
SYMLINK="$ROOT/runs"
if [[ -L "$SYMLINK" ]]; then
  rm "$SYMLINK"
elif [[ -d "$SYMLINK" ]]; then
  if [[ -z "$(ls -A "$SYMLINK" 2>/dev/null)" ]]; then
    rmdir "$SYMLINK"
  else
    echo "[storage] $SYMLINK is a non-empty real directory; leaving it alone" >&2
    SYMLINK=""
  fi
fi
if [[ -n "$SYMLINK" ]]; then
  ln -s "$RUNS_ROOT" "$SYMLINK"
  echo "[storage] symlink $SYMLINK -> $RUNS_ROOT"
fi

# -----------------------------------------------------------------------------
SFT_OUT="$RUNS_ROOT/sft_only"
RL_OUT="$RUNS_ROOT/rl_only"
S2R_SFT_OUT="$RUNS_ROOT/sft_cold_then_rl/sft_warmup"
S2R_RL_OUT="$RUNS_ROOT/sft_cold_then_rl/rl"
SIGNAL_OUT="$RUNS_ROOT/sft_signal_only"
mkdir -p "$SFT_OUT" "$RL_OUT" "$S2R_SFT_OUT" "$S2R_RL_OUT"
if [[ "$RUN_SIGNAL" != "0" ]]; then
  mkdir -p "$SIGNAL_OUT"
fi

export TOKENIZERS_PARALLELISM=false
export UNSLOTH_DISABLE_STATISTICS=1

# -----------------------------------------------------------------------------
# Prereqs: data files must exist. They are built by data_build/build_dataset.py
# from the parent submission/source root (it reads the source score-log folders there).
DATA_ROOT="$(cd "$ROOT/.." && pwd)"

if [[ ! -f "$ROOT/data/sft_exact_budget.jsonl" ]]; then
  echo "[prep] building dataset"
  (cd "$DATA_ROOT" && python3 "$ROOT/data_build/build_dataset.py" --out "$ROOT/data")
fi
if [[ ! -f "$ROOT/data/sft_train.jsonl" || ! -f "$ROOT/data/rl_train.jsonl" ]]; then
  echo "[prep] splitting data"
  (cd "$ROOT" && python3 src/prepare_sft_split.py \
    --source data/sft_exact_budget.jsonl \
    --out-dir data \
    --val-frac 0.15 --balance "$PREP_BALANCE" --rl-balance "$RL_BALANCE" --min-candidates 2 \
    --proposer gemini_flash gemini_2_5_pro)
fi
if [[ "$RUN_SIGNAL" != "0" && ( ! -f "$ROOT/data/sft_signal_train.jsonl" || ! -f "$ROOT/data/rl_signal_train.jsonl" ) ]]; then
  echo "[prep] splitting signal-only data"
  (cd "$ROOT" && python3 src/prepare_sft_split.py \
    --source data/sft_exact_budget.jsonl \
    --out-dir data \
    --variant-name signal \
    --val-frac 0.15 --balance "$PREP_BALANCE" --rl-balance "$RL_BALANCE" --filter-all-tied --min-candidates 2 \
    --proposer gemini_flash gemini_2_5_pro)
fi

SIGNAL_LINE="  SFT signal-only   -> disabled (RUN_SIGNAL=0)"
if [[ "$RUN_SIGNAL" != "0" ]]; then
  SIGNAL_LINE="  SFT signal-only   -> GPU $GPU_SIGNAL -> $SIGNAL_OUT/train.log"
fi

cat <<EOF
Launching experiments:
  SFT only          -> GPU $GPU_SFT -> $SFT_OUT/train.log (batch=$SFT_BATCH, accum=$SFT_GRAD_ACCUM)
  RL only           -> GPU $GPU_RL  -> $RL_OUT/train.log (batch=$RL_BATCH, accum=$RL_GRAD_ACCUM, generations=$NUM_GENERATIONS)
  SFT cold + RL     -> GPU $GPU_S2R -> $S2R_SFT_OUT/train.log then $S2R_RL_OUT/train.log
                      SFT batch=$S2R_SFT_BATCH accum=$S2R_SFT_GRAD_ACCUM; RL batch=$S2R_RL_BATCH accum=$S2R_RL_GRAD_ACCUM generations=$S2R_NUM_GENERATIONS
$SIGNAL_LINE
  Validation rows   -> $VAL_EVAL_ROWS (0 means full validation), batch=$VAL_BATCH_SIZE

Monitor:
  bash monitor_experiments.sh

Compare val metrics (once any eval has run):
  python3 src/compare_experiments.py

EOF

# --- Exp 1: SFT only ---------------------------------------------------------
(
  CUDA_VISIBLE_DEVICES="$GPU_SFT" \
  python3 -u src/train_sft_unsloth.py \
    --model "$MODEL" \
    --train-file data/sft_train.jsonl \
    --val-file   data/sft_val.jsonl \
    --output-dir "$SFT_OUT" \
    --num-epochs "$SFT_EPOCHS" \
    --per-device-batch-size "$SFT_BATCH" \
    --grad-accum "$SFT_GRAD_ACCUM" \
    --learning-rate 2e-4 \
    --lora-r 16 --lora-alpha 16 \
    --gradient-checkpointing "$GRADIENT_CHECKPOINTING" \
    --val-eval-steps 50 \
    --val-eval-rows "$VAL_EVAL_ROWS" \
    --val-batch-size "$VAL_BATCH_SIZE" \
    >"$SFT_OUT/train.log" 2>&1
  echo "[sft_only] DONE exit=$?" >> "$SFT_OUT/train.log"
) &
PID_SFT=$!

# --- Exp 2: RL only ----------------------------------------------------------
(
  CUDA_VISIBLE_DEVICES="$GPU_RL" \
  python3 -u src/train_grpo_unsloth.py \
    --model "$MODEL" \
    --train-file data/rl_train.jsonl \
    --val-file   data/rl_val.jsonl \
    --output-dir "$RL_OUT" \
    --num-train-epochs "$RL_EPOCHS" \
    --per-device-batch-size "$RL_BATCH" \
    --grad-accum "$RL_GRAD_ACCUM" \
    --num-generations "$NUM_GENERATIONS" \
    --learning-rate 5e-6 \
    --lora-r 16 --lora-alpha 16 \
    --gradient-checkpointing "$GRADIENT_CHECKPOINTING" \
    --val-eval-steps 50 \
    --val-eval-rows "$VAL_EVAL_ROWS" \
    --val-batch-size "$VAL_BATCH_SIZE" \
    >"$RL_OUT/train.log" 2>&1
  echo "[rl_only] DONE exit=$?" >> "$RL_OUT/train.log"
) &
PID_RL=$!

# --- Exp 3: SFT warmup then RL (sequential on same GPU) ----------------------
(
  CUDA_VISIBLE_DEVICES="$GPU_S2R" \
  python3 -u src/train_sft_unsloth.py \
    --model "$MODEL" \
    --train-file data/sft_train.jsonl \
    --val-file   data/sft_val.jsonl \
    --output-dir "$S2R_SFT_OUT" \
    --num-epochs "$S2R_SFT_EPOCHS" \
    --per-device-batch-size "$S2R_SFT_BATCH" \
    --grad-accum "$S2R_SFT_GRAD_ACCUM" \
    --learning-rate 2e-4 \
    --lora-r 16 --lora-alpha 16 \
    --gradient-checkpointing "$GRADIENT_CHECKPOINTING" \
    --val-eval-steps 50 \
    --val-eval-rows "$VAL_EVAL_ROWS" \
    --val-batch-size "$VAL_BATCH_SIZE" \
    >"$S2R_SFT_OUT/train.log" 2>&1
  echo "[sft_warmup] DONE exit=$?" >> "$S2R_SFT_OUT/train.log"

  S2R_RESUME_LORA="$S2R_SFT_OUT/best_lora"
  if [[ ! -f "$S2R_RESUME_LORA/adapter_config.json" ]]; then
    S2R_RESUME_LORA="$S2R_SFT_OUT/lora"
  fi
  echo "[sft_cold_then_rl] resume_lora=$S2R_RESUME_LORA" >> "$S2R_RL_OUT/train.log"

  CUDA_VISIBLE_DEVICES="$GPU_S2R" \
  python3 -u src/train_grpo_unsloth.py \
    --model "$MODEL" \
    --resume-lora "$S2R_RESUME_LORA" \
    --train-file data/rl_train.jsonl \
    --val-file   data/rl_val.jsonl \
    --output-dir "$S2R_RL_OUT" \
    --num-train-epochs "$S2R_RL_EPOCHS" \
    --per-device-batch-size "$S2R_RL_BATCH" \
    --grad-accum "$S2R_RL_GRAD_ACCUM" \
    --num-generations "$S2R_NUM_GENERATIONS" \
    --learning-rate 2e-6 \
    --lora-r 16 --lora-alpha 16 \
    --gradient-checkpointing "$GRADIENT_CHECKPOINTING" \
    --val-eval-steps 50 \
    --val-eval-rows "$VAL_EVAL_ROWS" \
    --val-batch-size "$VAL_BATCH_SIZE" \
    >"$S2R_RL_OUT/train.log" 2>&1
  echo "[sft_cold_then_rl] DONE exit=$?" >> "$S2R_RL_OUT/train.log"
) &
PID_S2R=$!

PIDS=("$PID_SFT" "$PID_RL" "$PID_S2R")

# --- Exp 4: SFT on non-degenerate rows only ---------------------------------
if [[ "$RUN_SIGNAL" != "0" ]]; then
(
  CUDA_VISIBLE_DEVICES="$GPU_SIGNAL" \
  python3 -u src/train_sft_unsloth.py \
    --model "$MODEL" \
    --train-file data/sft_signal_train.jsonl \
    --val-file   data/sft_signal_val.jsonl \
    --output-dir "$SIGNAL_OUT" \
    --num-epochs "$SFT_SIGNAL_EPOCHS" \
    --per-device-batch-size "$SIGNAL_BATCH" \
    --grad-accum "$SIGNAL_GRAD_ACCUM" \
    --learning-rate 2e-4 \
    --lora-r 16 --lora-alpha 16 \
    --gradient-checkpointing "$GRADIENT_CHECKPOINTING" \
    --val-eval-steps 50 \
    --val-eval-rows "$VAL_EVAL_ROWS" \
    --val-batch-size "$VAL_BATCH_SIZE" \
    >"$SIGNAL_OUT/train.log" 2>&1
  echo "[sft_signal_only] DONE exit=$?" >> "$SIGNAL_OUT/train.log"
) &
PID_SIGNAL=$!
PIDS+=("$PID_SIGNAL")
echo "PIDs: sft=$PID_SFT rl=$PID_RL s2r=$PID_S2R signal=$PID_SIGNAL"
else
echo "PIDs: sft=$PID_SFT rl=$PID_RL s2r=$PID_S2R"
fi

wait "${PIDS[@]}"
echo "[all experiments done]"
