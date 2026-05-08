# Allocation trainer

Train a small LLM (Qwen3.5-2B + LoRA via Unsloth) to predict the compute-optimal
hybrid allocation for a text-to-image system given
`(prompt, budget)`.

## Directory

```
allocation_trainer/
├── README.md                        # this file
├── RUNNING.md                       # full run / monitoring / metrics guide
├── launch_all_experiments.sh        # spawn experiments on separate GPUs
├── monitor_experiments.sh           # live-tail logs + val metrics
├── data_build/                      # build raw dataset from score logs
│   ├── build_dataset.py
│   └── reconstruct_struct_wise.py
├── data/                            # generated jsonl files used by training
│   ├── records.jsonl                # one per (prompt, source): full score matrix
│   ├── sft_allocation.jsonl         # legacy SFT view (ties in a list)
│   ├── sft_exact_budget.jsonl       # SFT v1: exact-budget, ties expanded
│   ├── sft_cap_budget.jsonl         # SFT v2: iter*par <= B, ties expanded
│   ├── dpo_pairs.jsonl              # (chosen, rejected) preference pairs
│   ├── rl_rollouts.jsonl            # (prompt, budget, rewards table) for RL
│   ├── sft_train.jsonl              # balanced SFT split; tied-best labels stay expanded
│   ├── sft_val.jsonl                # held-out validation (natural distribution)
│   ├── rl_train.jsonl               # de-duplicated GRPO env split, budget-balanced
│   ├── rl_val.jsonl                 # de-duplicated held-out GRPO env split
│   ├── sft_signal_train.jsonl       # optional SFT split with all-tied rows removed
│   ├── sft_signal_val.jsonl         # held-out validation for signal-only SFT
│   ├── split_meta.json              # settings used for the split
│   ├── stats.md                     # coverage/distribution report
│   └── README.md                    # schema docs for each file
├── src/                             # training / eval / inference code
│   ├── common.py                    # prompt template + reward function
│   ├── eval_allocation.py           # greedy-decode val evaluator
│   ├── prepare_sft_split.py         # prompt-level split + budget balancing
│   ├── train_sft_unsloth.py         # SFT with Qwen3.5 LoRA
│   ├── train_grpo_unsloth.py        # GRPO, optionally resumes from SFT
│   ├── infer_allocation.py          # CLI inference
│   └── compare_experiments.py       # side-by-side metric table / plot
└── runs -> runs_out/                        # symlink to actual run storage
```

## Experiments

| name               | what it does                                            |
|--------------------|---------------------------------------------------------|
| `sft_only`         | LoRA SFT on exact-budget targets, val every 50 steps    |
| `rl_only`          | GRPO from the base model, val every 50 steps            |
| `sft_cold_then_rl` | SFT warmup, then GRPO resuming from that LoRA adapter   |
| `sft_signal_only`  | LoRA SFT on non-all-tied exact-budget targets           |

One-time env setup (dedicated micromamba env `allocation_trainer`):

```bash
cd allocation_trainer
bash setup_env.sh
```

Run everything:

```bash
cd allocation_trainer
bash launch_all_experiments.sh
```

Default GPU assignment: 4 / 5 / 6 / 7. Override with
`GPU_SFT=4 GPU_RL=5 GPU_S2R=6 GPU_SIGNAL=7 bash launch_all_experiments.sh`.
Set `RUN_SIGNAL=0` to skip the fourth signal-only SFT lane.
On H200s, use
`SFT_BATCH=16 SFT_GRAD_ACCUM=1 RL_BATCH=16 RL_GRAD_ACCUM=1` to keep the same
effective batch as the default while reducing gradient accumulation overhead.

See `RUNNING.md` for full details on logging, metrics, what to look for, and
how to rerun a single experiment.

## Rebuilding the data

If you add new source folders or re-run the upstream T2I / ConceptMix eval:

```bash
# from the submission root, or from a source score-log root with the expected folders
python3 allocation_trainer/data_build/reconstruct_struct_wise.py  # if needed
python3 allocation_trainer/data_build/build_dataset.py
# from allocation_trainer/
python3 src/prepare_sft_split.py \
  --source data/sft_exact_budget.jsonl \
  --out-dir data \
  --val-frac 0.15 --balance upsample --rl-balance same --min-candidates 2 \
  --proposer gemini_flash gemini_2_5_pro

python3 src/prepare_sft_split.py \
  --source data/sft_exact_budget.jsonl \
  --out-dir data \
  --variant-name signal \
  --val-frac 0.15 --balance upsample --rl-balance same --filter-all-tied --min-candidates 2 \
  --proposer gemini_flash gemini_2_5_pro
```

## Inference

```bash
cd allocation_trainer
python3 src/infer_allocation.py \
  --base unsloth/Qwen3.5-2B \
  --adapter runs/sft_only/lora \
  --prompt "a tiny blue teddy bear on top of a red cube" \
  --budget 8
```
