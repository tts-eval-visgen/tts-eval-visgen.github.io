# Allocation RL dataset

Goal: train a small LLM that, given a text prompt and a compute budget,
predicts the compute-optimal split between iterative edit steps and parallel
branches for a downstream text-to-image system.

Every row ultimately traces back to ConceptMix-style prompts evaluated under
different `iter_N_parallel_M` configurations (N = edit steps, M = parallel
branches, budget = N * M).

## Files

- `records.jsonl` — ground truth, one row per (proposer, k_concepts, prompt).
  Contains the full `score_matrix` keyed by `"Ni_Mp"` and a `by_budget` view.

- `sft_allocation.jsonl` — legacy SFT view: one row per (record, budget) with a
  `best_allocations` *list* so a trainer can pick any tied-best target.

- `sft_exact_budget.jsonl` — preferred SFT view: one row per
  (prompt, budget, tied-best-config) where `iter_steps * parallel_branches == budget`.
  Ties are expanded so every valid target is a separate training example.

- `sft_cap_budget.jsonl` — "use at most B" view: one row per
  (prompt, budget, tied-best-config) where `iter_steps * parallel_branches <= budget`.
  Lets the model learn compute-optimality (a cheap config can beat a bigger one).

- `dpo_pairs.jsonl` — preference pairs (chosen vs rejected allocation) for each
  (prompt, budget) whose score gap >= the threshold used when building.

- `rl_rollouts.jsonl` — one row per (prompt, budget) with the full
  `{action: reward}` table. Use for GRPO / REINFORCE / reward-model training.

- `sft_train.jsonl` / `sft_val.jsonl` — prompt-level train/val split for SFT.
  Training is budget-balanced with upsampling by default; tied-best labels remain
  expanded so multiple good allocations become separate supervised examples.

- `rl_train.jsonl` / `rl_val.jsonl` — prompt-level train/val split for GRPO.
  The train split is budget-balanced by default, but tie-expanded SFT rows are
  collapsed to one reward environment per prompt/budget/reward table.

- `sft_signal_train.jsonl` / `sft_signal_val.jsonl` — optional diagnostic SFT
  split generated with `--variant-name signal --filter-all-tied`.

- `stats.md` — coverage / distribution summary.

## Fields worth knowing

- `proposer`: "gemini_flash", "gemini_2_5_pro", or "none". Multiple T2I pipelines were run;
  treat as a categorical feature or filter to a single proposer at train time.
- `k_concepts`: how many concepts the prompt is composed of (1..7). Harder
  prompts (higher k) tend to benefit more from large budgets.
- `config` / `iter_steps` / `parallel_branches` / `config_budget_used`: the
  supervised target for SFT rows.
- `candidate_scores`: the full `{alloc: score}` set the target was chosen from,
  useful for reward-model or ranking losses.
- `num_candidates` / `num_tied_best`: filter out degenerate rows with
  `num_candidates >= 3` (or similar) if you want cleaner signal.

## Allocation encoding

`"Ni_Mp"` means N iterative edit steps times M parallel branches. Examples:
- `"1i_8p"` = pure parallel, 8 branches, budget 8
- `"8i_1p"` = pure iterative, 8 steps, budget 8
- `"4i_2p"` = 4 iterative steps x 2 parallel branches, budget 8
