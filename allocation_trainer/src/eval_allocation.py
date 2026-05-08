"""Reusable val-set evaluation for SFT + GRPO models."""
from __future__ import annotations

import json
import os
import random
from collections import defaultdict
from typing import Dict, List, Optional, Sequence

import torch
from transformers import PreTrainedTokenizerBase

from common import (
    ALLOC_RX,
    build_chat,
    is_tied_best,
    parse_allocation,
    reward_from_candidate,
)


def _render(tokenizer: PreTrainedTokenizerBase, prompt: str, budget: int) -> str:
    """Build the tokenized input string via the model's chat template, non-thinking."""
    msgs = build_chat(prompt, budget, assistant_completion=None)
    # enable_thinking=False is important for Qwen3.5 to suppress <think> output at inference.
    text = tokenizer.apply_chat_template(
        msgs,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    return text


def _text_tokenizer(tokenizer: PreTrainedTokenizerBase):
    """Return the underlying text tokenizer for Qwen3.5 VLM processors."""
    return getattr(tokenizer, "tokenizer", tokenizer)


def load_val_rows(path: str) -> List[dict]:
    rows: List[dict] = []
    with open(path) as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def select_eval_rows(
    val_rows: Sequence[dict],
    max_rows: Optional[int],
    *,
    seed: int = 13,
) -> List[dict]:
    """Deterministically sample a budget-stratified validation subset."""
    rows = list(val_rows)
    if max_rows is None or max_rows <= 0 or max_rows >= len(rows):
        return rows

    buckets: Dict[int, List[tuple[int, dict]]] = defaultdict(list)
    for index, row in enumerate(rows):
        buckets[int(row["budget"])].append((index, row))

    budgets = sorted(buckets)
    quotas = {budget: max_rows // len(budgets) for budget in budgets}
    for budget in budgets[: max_rows % len(budgets)]:
        quotas[budget] += 1

    selected: List[tuple[int, dict]] = []
    remaining = max_rows
    capacities = {budget: len(items) for budget, items in buckets.items()}

    # First pass: equal quota per budget, capped by available rows.
    for budget in budgets:
        take = min(quotas[budget], capacities[budget])
        if take <= 0:
            continue
        rnd = random.Random(seed + budget)
        selected.extend(rnd.sample(buckets[budget], k=take))
        remaining -= take
        capacities[budget] -= take

    # Redistribute leftover slots if a budget had fewer rows than its quota.
    if remaining > 0:
        chosen_indices = {index for index, _ in selected}
        leftovers: List[tuple[int, dict]] = []
        for budget in budgets:
            leftovers.extend((index, row) for index, row in buckets[budget] if index not in chosen_indices)
        rnd = random.Random(seed + 10_000)
        selected.extend(rnd.sample(leftovers, k=min(remaining, len(leftovers))))

    selected.sort(key=lambda item: item[0])
    return [row for _, row in selected]


@torch.inference_mode()
def evaluate(
    model,
    tokenizer: PreTrainedTokenizerBase,
    val_rows: Sequence[dict],
    device: Optional[torch.device] = None,
    max_new_tokens: int = 16,
    max_rows: Optional[int] = None,
    batch_size: int = 64,
    print_every: int = 0,
) -> Dict[str, float]:
    """
    Greedy-decode an allocation for each val row and compute metrics:

      - exact_match:     pred == target_config (the tied-best target we supervised on)
      - tied_best_acc:   pred is any tied-best allocation for the prompt+budget
      - budget_valid:    pred respects N*M == budget
      - mean_reward:     average score looked up from candidate_scores[pred]
                         (0 if not scored / invalid)
    """
    if device is None:
        device = next(model.parameters()).device

    model.eval()

    val_rows = select_eval_rows(val_rows, max_rows)

    n = len(val_rows)
    exact = 0
    tied = 0
    valid = 0
    reward_sum = 0.0
    per_budget: Dict[int, Dict[str, float]] = {}
    per_env: Dict[str, Dict[str, object]] = {}

    # Qwen3.5 is VLM-capable, but this allocation task is text-only. Use the
    # underlying tokenizer so the processor never tries to load images.
    text_tok = _text_tokenizer(tokenizer)
    if text_tok.pad_token_id is None:
        text_tok.pad_token = text_tok.eos_token
    old_padding_side = getattr(text_tok, "padding_side", "right")
    text_tok.padding_side = "left"
    rendered = [_render(tokenizer, r["prompt"], int(r["budget"])) for r in val_rows]
    batch_size = max(1, int(batch_size))

    try:
        for start in range(0, n, batch_size):
            batch_rows = val_rows[start : start + batch_size]
            batch_texts = rendered[start : start + batch_size]
            enc = text_tok(batch_texts, return_tensors="pt", padding=True).to(device)
            out = model.generate(
                **enc,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=text_tok.pad_token_id or text_tok.eos_token_id,
                eos_token_id=text_tok.eos_token_id,
            )
            gen_ids_batch = out[:, enc["input_ids"].size(1):]
            pred_texts = text_tok.batch_decode(gen_ids_batch, skip_special_tokens=True)

            for offset, (r, pred_text) in enumerate(zip(batch_rows, pred_texts)):
                i = start + offset
                parsed = parse_allocation(pred_text.strip())
                pred = f"{parsed[0]}i_{parsed[1]}p" if parsed else ""
                budget = int(r["budget"])
                cands: Dict[str, float] = r.get("candidate_scores") or {}

                # exact match
                if pred == r["config"]:
                    exact += 1
                # tied-best
                if is_tied_best(pred, cands):
                    tied += 1
                # budget valid
                if parsed is not None and parsed[0] * parsed[1] == budget and parsed[0] >= 1 and parsed[1] >= 1:
                    valid += 1
                # reward
                rw = reward_from_candidate(pred, cands, budget)
                reward_sum += rw

                env_key = json.dumps(
                    {
                        "prompt": r["prompt"],
                        "budget": budget,
                        "candidate_scores": sorted(cands.items()),
                    },
                    sort_keys=True,
                    ensure_ascii=False,
                )
                per_env.setdefault(
                    env_key,
                    {
                        "budget": budget,
                        "pred": pred,
                        "parsed": parsed,
                        "candidate_scores": cands,
                        "reward": rw,
                    },
                )

                bk = per_budget.setdefault(
                    budget, {"n": 0, "exact": 0, "tied": 0, "valid": 0, "reward": 0.0}
                )
                bk["n"] += 1
                bk["exact"] += int(pred == r["config"])
                bk["tied"] += int(is_tied_best(pred, cands))
                bk["valid"] += int(parsed is not None and parsed[0] * parsed[1] == budget)
                bk["reward"] += rw

                if print_every and (i + 1) % print_every == 0:
                    print(
                        f"  [{i+1}/{n}] B={budget} target={r['config']} pred={pred!r} "
                        f"reward={rw:.3f}"
                    )
    finally:
        text_tok.padding_side = old_padding_side

    metrics = {
        "val_exact_match": exact / n if n else 0.0,
        "val_tied_best_acc": tied / n if n else 0.0,
        "val_budget_valid": valid / n if n else 0.0,
        "val_mean_reward": reward_sum / n if n else 0.0,
        "val_rows": float(n),
    }
    env_n = len(per_env)
    if env_n:
        env_tied = 0
        env_valid = 0
        env_reward = 0.0
        env_per_budget: Dict[int, Dict[str, float]] = {}
        for d in per_env.values():
            budget = int(d["budget"])
            pred = str(d["pred"])
            parsed = d["parsed"]
            cands = d["candidate_scores"]
            rw = float(d["reward"])
            env_tied += int(is_tied_best(pred, cands))
            env_valid += int(parsed is not None and parsed[0] * parsed[1] == budget)
            env_reward += rw
            bk = env_per_budget.setdefault(budget, {"n": 0, "tied": 0, "valid": 0, "reward": 0.0})
            bk["n"] += 1
            bk["tied"] += int(is_tied_best(pred, cands))
            bk["valid"] += int(parsed is not None and parsed[0] * parsed[1] == budget)
            bk["reward"] += rw
        metrics.update(
            {
                "val_env_rows": float(env_n),
                "val_env_tied_best_acc": env_tied / env_n,
                "val_env_budget_valid": env_valid / env_n,
                "val_env_mean_reward": env_reward / env_n,
            }
        )
        for b, d in sorted(env_per_budget.items()):
            metrics[f"val_env_tied_B{b}"] = d["tied"] / d["n"] if d["n"] else 0.0
            metrics[f"val_env_reward_B{b}"] = d["reward"] / d["n"] if d["n"] else 0.0
            metrics[f"val_env_n_B{b}"] = float(d["n"])
    # per-budget breakdown
    for b, d in sorted(per_budget.items()):
        metrics[f"val_exact_B{b}"] = d["exact"] / d["n"] if d["n"] else 0.0
        metrics[f"val_tied_B{b}"] = d["tied"] / d["n"] if d["n"] else 0.0
        metrics[f"val_reward_B{b}"] = d["reward"] / d["n"] if d["n"] else 0.0
        metrics[f"val_n_B{b}"] = float(d["n"])
    return metrics


def append_val_log(path: str, step: int, metrics: Dict[str, float]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        payload = {"global_step": step, **metrics}
        f.write(json.dumps(payload) + "\n")
