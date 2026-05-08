#!/usr/bin/env python3
"""
Turn sft_exact_budget.jsonl into train/val splits for the allocation SFT task.

Key choices:
- Prompt-level split: every row for a given prompt goes to exactly one split, so
  the model can't memorize a prompt in train and get rewarded for it in val.
- Per-budget balancing on the train split only: upsample by default so each
  budget bin contributes the same number of rows without dropping examples.
- Ties: rows are already expanded so each tied-best config is its own row; we
  deduplicate multiple rows with the same (prompt, budget, config) (there shouldn't
  be any, but be defensive).
- GRPO: also writes one-row-per-reward-environment splits, because GRPO reward
  uses the full candidate score table rather than a single tied target label.
- Val split keeps natural distribution so validation metrics reflect deployment.

Output format:
  {
    "prompt": ...,
    "budget": ...,
    "config": "Ni_Mp",
    "iter_steps": N,
    "parallel_branches": M,
    "k_concepts": ...,
    "proposer": ...,
    "num_candidates": ...,
    "num_tied_best": ...,
    "all_tied": bool,
    "candidate_scores": {alloc: score},  # kept for analysis, not used during SFT
    "source_id": ...,
  }
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Tuple


def _row_key(row: dict) -> Tuple[str, int, str]:
    return (row["prompt"], int(row["budget"]), row["config"])


def _prompt_hash(prompt: str, seed: int) -> int:
    return int(hashlib.md5(f"{seed}:{prompt}".encode("utf-8")).hexdigest(), 16)


def load_rows(path: str) -> List[dict]:
    rows: List[dict] = []
    seen: set = set()
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            key = _row_key(r)
            if key in seen:
                continue
            seen.add(key)
            rows.append(r)
    return rows


def split_by_prompt(rows: List[dict], val_frac: float, seed: int) -> Tuple[List[dict], List[dict]]:
    """Hash each prompt independently so filtered variants keep the same prompt assignment."""
    prompts = sorted({r["prompt"] for r in rows})
    scale = 10**12
    prompt_buckets = {p: (_prompt_hash(p, seed) % scale) / scale for p in prompts}
    val_prompts = {p for p, bucket in prompt_buckets.items() if bucket < val_frac}
    if prompts and not val_prompts:
        val_prompts = {min(prompts, key=lambda p: prompt_buckets[p])}
    train = [r for r in rows if r["prompt"] not in val_prompts]
    val = [r for r in rows if r["prompt"] in val_prompts]
    return train, val


def balance_budgets(rows: List[dict], seed: int, strategy: str = "downsample") -> List[dict]:
    """
    Make each budget bin contribute the same number of rows.

    strategy:
      - "downsample": every bin shrinks to the smallest bin
      - "median":     every bin is sampled (with replacement if upsampling) to the median bin size
      - "upsample":   every bin is oversampled to the largest bin size
      - "none":       no balancing
    """
    if strategy == "none":
        return rows
    rnd = random.Random(seed)
    buckets: Dict[int, List[dict]] = defaultdict(list)
    for r in rows:
        buckets[int(r["budget"])].append(r)
    sizes = {b: len(rs) for b, rs in buckets.items()}
    if strategy == "downsample":
        target = min(sizes.values())
    elif strategy == "upsample":
        target = max(sizes.values())
    elif strategy == "median":
        vals = sorted(sizes.values())
        target = vals[len(vals) // 2]
    else:
        raise ValueError(f"unknown strategy {strategy!r}")

    out: List[dict] = []
    for b, rs in buckets.items():
        rnd.shuffle(rs)
        if len(rs) >= target:
            out.extend(rs[:target])
        else:
            # upsample with replacement
            out.extend(rs)
            need = target - len(rs)
            out.extend(rnd.choices(rs, k=need))
    rnd.shuffle(out)
    return out


def to_sft_row(r: dict) -> dict:
    return {
        "prompt": r["prompt"],
        "budget": int(r["budget"]),
        "config": r["config"],
        "iter_steps": int(r["iter_steps"]),
        "parallel_branches": int(r["parallel_branches"]),
        "k_concepts": r.get("k_concepts"),
        "proposer": r.get("proposer"),
        "source_kind": r.get("source_kind"),
        "benchmark": r.get("benchmark"),
        "num_candidates": r.get("num_candidates"),
        "num_tied_best": r.get("num_tied_best"),
        "all_tied": r.get("all_tied"),
        "candidate_scores": r.get("candidate_scores"),
        "source_id": r.get("id"),
    }


def _candidate_key(row: dict) -> Tuple[Tuple[str, float], ...]:
    """Stable key for one allocation environment's reward table."""
    return tuple(sorted((row.get("candidate_scores") or {}).items()))


def to_rl_env_rows(rows: List[dict], seed: int) -> List[dict]:
    """
    Collapse tie-expanded SFT rows into one GRPO environment per prompt+budget.

    SFT intentionally keeps one row per tied-best label. GRPO should not: the
    reward function only needs one prompt, one budget, and the full reward table.
    Keeping tie-expanded rows in GRPO would overweight prompts with many tied
    labels without adding new feedback.
    """
    grouped: Dict[Tuple[str, int, Tuple[Tuple[str, float], ...]], List[dict]] = defaultdict(list)
    for r in rows:
        grouped[(r["prompt"], int(r["budget"]), _candidate_key(r))].append(r)

    rnd = random.Random(seed)
    out: List[dict] = []
    for (_, _, _), group in grouped.items():
        # Pick a deterministic representative for metadata, while preserving all
        # tied-best configs explicitly.
        group = sorted(group, key=lambda x: x["config"])
        rep = group[0]
        cands = rep.get("candidate_scores") or {}
        best_score = max(cands.values()) if cands else 0.0
        tied = sorted(a for a, s in cands.items() if abs(float(s) - float(best_score)) <= 1e-6)
        target = rnd.choice(tied) if tied else rep["config"]
        m = re.fullmatch(r"(\d+)i_(\d+)p", target)
        if m is None:
            continue
        it, pa = int(m.group(1)), int(m.group(2))
        out.append(
            {
                "prompt": rep["prompt"],
                "budget": int(rep["budget"]),
                "config": target,
                "iter_steps": it,
                "parallel_branches": pa,
                "best_allocations": tied,
                "k_concepts": rep.get("k_concepts"),
                "proposer": rep.get("proposer"),
                "source_kind": rep.get("source_kind"),
                "benchmark": rep.get("benchmark"),
                "num_candidates": rep.get("num_candidates"),
                "num_tied_best": len(tied),
                "all_tied": rep.get("all_tied"),
                "candidate_scores": cands,
                "source_ids": [r.get("id") for r in group],
            }
        )
    rnd.shuffle(out)
    return out


def write_jsonl(path: str, rows: List[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def split_file_names(variant_name: Optional[str]) -> Tuple[str, str, str, str, str]:
    if not variant_name:
        return (
            "sft_train.jsonl",
            "sft_val.jsonl",
            "rl_train.jsonl",
            "rl_val.jsonl",
            "split_meta.json",
        )
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", variant_name).strip("_")
    if not safe:
        raise ValueError("--variant-name must contain at least one alphanumeric character")
    return (
        f"sft_{safe}_train.jsonl",
        f"sft_{safe}_val.jsonl",
        f"rl_{safe}_train.jsonl",
        f"rl_{safe}_val.jsonl",
        f"split_meta_{safe}.json",
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--source",
        default="data/sft_exact_budget.jsonl",
        help="path to the exact-budget SFT jsonl (from data_build/build_dataset.py)",
    )
    ap.add_argument("--out-dir", default="data")
    ap.add_argument(
        "--variant-name",
        default=None,
        help=(
            "Optional output variant suffix. For example, --variant-name signal writes "
            "sft_signal_train.jsonl, rl_signal_train.jsonl, and split_meta_signal.json."
        ),
    )
    ap.add_argument("--val-frac", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument(
        "--proposer",
        nargs="+",
        default=["gemini_flash", "gemini_2_5_pro"],
        help="which proposer tags to keep (default: both)",
    )
    ap.add_argument(
        "--balance",
        choices=["none", "downsample", "median", "upsample"],
        default="upsample",
        help="per-budget balancing strategy applied to the training split only",
    )
    ap.add_argument(
        "--rl-balance",
        choices=["same", "none", "downsample", "median", "upsample"],
        default="same",
        help="budget balancing for one-row-per-environment GRPO split; 'same' reuses --balance",
    )
    ap.add_argument(
        "--filter-all-tied",
        action="store_true",
        help="drop rows where every candidate scored equal (no signal to learn from)",
    )
    ap.add_argument(
        "--min-candidates",
        type=int,
        default=2,
        help="drop rows whose candidate set has fewer than this many configs",
    )
    args = ap.parse_args()

    rows = load_rows(args.source)
    print(f"Loaded {len(rows)} rows from {args.source}")

    # Filter before splitting so we don't leak filtered prompts.
    if args.proposer:
        allow = set(args.proposer)
        rows = [r for r in rows if r.get("proposer") in allow]
        print(f"  after proposer filter {args.proposer}: {len(rows)}")

    if args.min_candidates and args.min_candidates > 1:
        rows = [r for r in rows if r.get("num_candidates", 0) >= args.min_candidates]
        print(f"  after min_candidates>={args.min_candidates}: {len(rows)}")

    if args.filter_all_tied:
        rows = [r for r in rows if not r.get("all_tied")]
        print(f"  after dropping all_tied rows: {len(rows)}")

    train, val = split_by_prompt(rows, args.val_frac, args.seed)
    print(f"Split (by prompt): train={len(train)} val={len(val)}")
    train_prompts = len({r['prompt'] for r in train})
    val_prompts = len({r['prompt'] for r in val})
    print(f"  unique prompts: train={train_prompts}  val={val_prompts}")

    # Budget distribution before balancing.
    print("  train budget counts (pre-balance):", dict(Counter(r['budget'] for r in train)))
    print("  val   budget counts:              ", dict(Counter(r['budget'] for r in val)))

    train_bal = balance_budgets(train, args.seed, strategy=args.balance)
    print(f"After balancing ({args.balance}): train={len(train_bal)}")
    print("  train budget counts (post-balance):", dict(Counter(r['budget'] for r in train_bal)))

    train_out = [to_sft_row(r) for r in train_bal]
    val_out = [to_sft_row(r) for r in val]

    rl_balance = args.balance if args.rl_balance == "same" else args.rl_balance
    rl_train_env = to_rl_env_rows(train, args.seed)
    rl_val_env = to_rl_env_rows(val, args.seed)
    print("  rl train budget counts (pre-balance):", dict(Counter(r['budget'] for r in rl_train_env)))
    rl_train_env = balance_budgets(rl_train_env, args.seed, strategy=rl_balance)
    print(f"After RL balancing ({rl_balance}): rl_train={len(rl_train_env)} rl_val={len(rl_val_env)}")
    print("  rl train budget counts (post-balance):", dict(Counter(r['budget'] for r in rl_train_env)))

    sft_train_name, sft_val_name, rl_train_name, rl_val_name, meta_name = split_file_names(
        args.variant_name
    )

    write_jsonl(os.path.join(args.out_dir, sft_train_name), train_out)
    write_jsonl(os.path.join(args.out_dir, sft_val_name), val_out)
    write_jsonl(os.path.join(args.out_dir, rl_train_name), rl_train_env)
    write_jsonl(os.path.join(args.out_dir, rl_val_name), rl_val_env)
    meta = {
        "source": args.source,
        "val_frac": args.val_frac,
        "seed": args.seed,
        "split_method": "hash_threshold_by_prompt",
        "proposer_filter": args.proposer,
        "balance": args.balance,
        "rl_balance": rl_balance,
        "min_candidates": args.min_candidates,
        "filter_all_tied": args.filter_all_tied,
        "train_rows": len(train_out),
        "val_rows": len(val_out),
        "rl_train_rows": len(rl_train_env),
        "rl_val_rows": len(rl_val_env),
        "train_prompts": train_prompts,
        "val_prompts": val_prompts,
    }
    with open(os.path.join(args.out_dir, meta_name), "w") as f:
        json.dump(meta, f, indent=2)

    print(f"\nWrote {args.out_dir}/{sft_train_name}  ({len(train_out)} rows)")
    print(f"Wrote {args.out_dir}/{sft_val_name}    ({len(val_out)} rows)")
    print(f"Wrote {args.out_dir}/{rl_train_name}   ({len(rl_train_env)} rows)")
    print(f"Wrote {args.out_dir}/{rl_val_name}     ({len(rl_val_env)} rows)")
    print(f"Wrote {args.out_dir}/{meta_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
