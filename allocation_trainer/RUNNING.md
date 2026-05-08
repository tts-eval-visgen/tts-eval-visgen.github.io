# Running the allocation-trainer experiments

Run everything from `allocation_trainer/` unless otherwise noted.

## One-time environment setup

A dedicated micromamba env `allocation_trainer` holds torch 2.6 (cu124),
Unsloth, transformers v5 (Qwen3.5 requires it), TRL (GRPO), and PEFT.

```bash
bash setup_env.sh
```

This is idempotent — re-running just upgrades the Python packages.
If you'd rather use a different env name:

```bash
ENV_NAME=my_env bash setup_env.sh
```

The launcher auto-detects and activates the env on the fly; you don't need
to `micromamba activate` manually.

## Storage

- Default run storage: `allocation_trainer/runs_out`
  (symlinked to `allocation_trainer/runs/`).
- Fallback: `allocation_trainer/runs_out_fallback` (auto-picked if
  the main run path has <20 GB free).
- Override: `RUNS_ROOT=/path bash launch_all_experiments.sh`

Per-experiment layout:

```
runs/<experiment>/
├── train.log                   # stdout+stderr (tail this)
├── val_metrics.jsonl           # every --val-eval-steps
├── launch_args.json            # CLI args for reproducibility
├── checkpoint-<step>/          # HF checkpoint (save_total_limit=3)
├── best_lora/                  # best adapter by custom generation val metric
├── best_metrics.json           # metric/step that produced best_lora
└── lora/                       # final LoRA adapter
```

LoRA adapters are ~40 MB each; intermediate checkpoints are similar.
The full merged-16bit bf16 model is **not** saved by default (saves ~4 GB
per run); pass `--save-merged-16bit` to `train_sft_unsloth.py` if you want it.
For inference and downstream experiments, prefer `best_lora/` when present.
The `sft_cold_then_rl` lane automatically resumes RL from the SFT warmup
`best_lora/`, falling back to final `lora/` only if no best adapter was saved.

## One-command launch

```bash
bash launch_all_experiments.sh
```

Defaults:
- Exp 1 `sft_only`: GPU 4, 3 epochs
- Exp 2 `rl_only`: GPU 5, 3 epochs
- Exp 3 `sft_cold_then_rl`: GPU 6 (SFT 2 epochs then RL 2 epochs)
- Exp 4 `sft_signal_only`: GPU 7, 3 epochs, drops all-tied rows

Env overrides:

```bash
GPU_SFT=4 GPU_RL=5 GPU_S2R=6 GPU_SIGNAL=7 \
SFT_EPOCHS=3 RL_EPOCHS=3 S2R_SFT_EPOCHS=2 S2R_RL_EPOCHS=2 SFT_SIGNAL_EPOCHS=3 \
SFT_BATCH=16 SFT_GRAD_ACCUM=1 RL_BATCH=16 RL_GRAD_ACCUM=1 \
MODEL=unsloth/Qwen3.5-2B \
bash launch_all_experiments.sh
```

Set `RUN_SIGNAL=0` to run only the three original lanes. The main SFT data keeps
tie-expanded best allocations; `sft_signal_only` is the diagnostic lane that
removes degenerate all-tied rows.
The launcher defaults to `VAL_EVAL_ROWS=0`, meaning every periodic validation
uses the full validation split. Set `VAL_EVAL_ROWS=200` to restore the faster
budget-stratified subset behavior. Validation generation is batched separately
from training with `VAL_BATCH_SIZE` / `--val-batch-size`; the H200 default is 64.

On H200s, `SFT_BATCH=16 SFT_GRAD_ACCUM=1 RL_BATCH=16 RL_GRAD_ACCUM=1` keeps the
same effective batch as the original `8 x 2` setting while using less gradient
accumulation overhead. `RL_BATCH` must be divisible by `NUM_GENERATIONS`
(default 8), because GRPO groups completions by prompt.

## Monitoring

In another shell:

```bash
bash monitor_experiments.sh           # 15-second refresh
INTERVAL=30 bash monitor_experiments.sh
```

Shows per-GPU util/memory plus the last few log lines and the latest val
metrics per run. Ctrl-C to exit.

Comparison table/plot:

```bash
python3 src/compare_experiments.py
python3 src/compare_experiments.py --plot    # writes runs/comparison.png
```

Tail one run directly:

```bash
tail -f runs/sft_only/train.log
tail -f runs/rl_only/train.log
tail -f runs/sft_cold_then_rl/sft_warmup/train.log
tail -f runs/sft_cold_then_rl/rl/train.log
tail -f runs/sft_signal_only/train.log
```

## Metrics

Every `--val-eval-steps` the training scripts greedy-decode an allocation for
the validation split and log these to `val_metrics.jsonl`. `--val-eval-rows <= 0`
means full validation; a positive value uses a deterministic budget-stratified
sample of up to that many rows. Final eval always runs on the full val split.
`--val-batch-size` controls only validation generation throughput.

| metric | definition |
|---|---|
| `val_exact_match` | prediction equals the tied-best target the row was supervised on |
| `val_tied_best_acc` | prediction is any tied-best allocation (use this as the real metric) |
| `val_env_tied_best_acc` | same as tied-best, but de-duplicated by unique prompt/budget/reward table |
| `val_budget_valid` | prediction respects `N*M == budget` |
| `val_mean_reward` | average `candidate_scores[pred]` (0 if invalid / out of set) |
| `val_env_mean_reward` | same reward metric on unique prompt/budget/reward environments |
| `val_exact_B<B>`, `val_reward_B<B>`, `val_tied_B<B>` | per-budget breakdowns |

`best_lora/` is updated whenever `--best-metric` improves. The default metric is
`val_env_tied_best_acc`, because the allocation policy should choose any
best-scoring tied allocation and the metric is de-duplicated across
tie-expanded rows.

### SFT (Exp 1 + Exp 3 phase 1)

- `loss` from the trainer log should drop from ~3-4 to under 1 within a few
  hundred steps. If it stalls above 2, check chat-template rendering.
- `val_exact_match` climbs past 0.6 quickly, plateaus around 0.75-0.90.
  The ceiling is capped by ties: multiple best allocations share a prompt+budget.
- `val_tied_best_acc` is the real metric; aim for 0.85-0.95.
- `val_budget_valid` should be ≥0.99 once the "valid allocations" list in
  the user message takes effect.
- `val_mean_reward` is upper-bounded by the oracle mean (argmax per row).

Expected wall time: 5-15 min per epoch at effective batch 16.

### RL (Exp 2 + Exp 3 phase 2)

- `reward/mean` from GRPO trainer should climb from ~0 toward the oracle mean.
- `kl` (vs reference) should stay under ~0.05; if it balloons lower `--kl-beta`
  or `--learning-rate`.
- `completions/len_mean` should stay short (~4-8 tokens, which is `Ni_Mp`).
  If it blows up, the format bonus isn't pulling the policy; bump it or
  strengthen the system message.
- `val_tied_best_acc`: Exp 2 usually starts very low (base model has no
  prior on our output format) and may not reach SFT-level accuracy in 3 epochs.
  Exp 3 starts near SFT's accuracy and should climb from there.

GRPO is ~4-6× slower than SFT at equivalent step counts because each prompt
generates 8 completions. Expect:
- Exp 2: 2-4 hours for 3 epochs
- Exp 3 phase 2: 1-2 hours for 2 epochs (shorter because SFT warmup has
  already placed the policy in a format-valid region)

### Red flags

- **Loss -> NaN**: lower LR 2-5×.
- **OOM**: lower `--per-device-batch-size`, then `--max-seq-length`.
- **`val_budget_valid` stuck near 0**: chat template not applied; first entries
  in `train.log` should show the rendered prompt text.
- **GRPO reward plateau near 0**: base model can't emit `Ni_Mp` format. Use SFT
  warmup (Exp 3) or increase `--format-bonus`.

## Inference quick-check

```bash
python3 src/infer_allocation.py \
  --base unsloth/Qwen3.5-2B \
  --adapter runs/sft_only/lora \
  --prompt "a huge teddy bear standing next to a tiny blue volcano" \
  --budget 8
```

Expected:

```json
{
  "prompt": "...",
  "budget": 8,
  "raw_completion": " 4i_2p",
  "allocation": "4i_2p",
  "iter_steps": 4,
  "parallel_branches": 2,
  "budget_used": 8,
  "budget_valid": true
}
```

## Rerunning a single experiment

```bash
# Just SFT:
CUDA_VISIBLE_DEVICES=4 python3 -u src/train_sft_unsloth.py \
  --train-file data/sft_train.jsonl \
  --val-file   data/sft_val.jsonl \
  --output-dir runs/sft_only \
  --num-epochs 3 \
  > runs/sft_only/train.log 2>&1

# Just GRPO from base:
CUDA_VISIBLE_DEVICES=5 python3 -u src/train_grpo_unsloth.py \
  --train-file data/rl_train.jsonl \
  --val-file   data/rl_val.jsonl \
  --output-dir runs/rl_only \
  --num-train-epochs 3 \
  > runs/rl_only/train.log 2>&1

# GRPO from an existing SFT LoRA:
CUDA_VISIBLE_DEVICES=6 python3 -u src/train_grpo_unsloth.py \
  --resume-lora runs/sft_cold_then_rl/sft_warmup/lora \
  --train-file data/rl_train.jsonl \
  --val-file   data/rl_val.jsonl \
  --output-dir runs/sft_cold_then_rl/rl \
  --num-train-epochs 2 \
  > runs/sft_cold_then_rl/rl/train.log 2>&1

# Signal-only SFT:
CUDA_VISIBLE_DEVICES=7 python3 -u src/train_sft_unsloth.py \
  --train-file data/sft_signal_train.jsonl \
  --val-file   data/sft_signal_val.jsonl \
  --output-dir runs/sft_signal_only \
  --num-epochs 3 \
  > runs/sft_signal_only/train.log 2>&1
```
