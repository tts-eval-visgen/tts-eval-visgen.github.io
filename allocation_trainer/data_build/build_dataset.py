#!/usr/bin/env python3
"""
Build a dataset for training an LLM to predict the compute-optimal
iterative-vs-parallel allocation given a text prompt and a max budget.

Inputs (in cwd):
  conceptmix_parallel_and_iterative_k={1..7}_qwen_run_with_gemini_flash_proposer/
    conceptmix_k{K}/
      <prompt_id>/struct_wise_sample_scores.json       # per-prompt per-config mean score
      [<prompt_id>/prompt.json]                        # k=1..5
      [previously_run_prompts.json]                    # k=6,7 (list indexed by dir int)
      config.json

Outputs (default ../allocation_trainer/data/):
  records.jsonl            # one row per (k, prompt_id): full score matrix keyed by allocation
  sft_allocation.jsonl     # (prompt, budget, options) -> best_allocation_targets + scores (SFT)
  dpo_pairs.jsonl          # (prompt, budget, chosen, rejected, score_gap)
  rl_rollouts.jsonl        # (prompt, budget, allocations: {(iter,par): score}) for online RL
  stats.md                 # coverage / distribution summary

Allocation encoding: "Ni_Mp" -> iter=N edit steps, par=M parallel branches, budget=N*M.

Notes:
  - iter_1_parallel_{max_edit_steps} is a legacy key only present in k=1..5; we resolve
    its concrete budget using config.json (and merge it into the matrix as
    iter_1_parallel_<max_edit_steps>).
  - iter_N_parallel_1 with N>=2 is "pure iterative" (budget=N).
  - The prompt-dir naming differs: k=1..5 uses 1-indexed dirs with per-prompt prompt.json;
    k=6,7 uses 0-indexed dirs and previously_run_prompts.json[dir_id].

Usage (run from the root containing the source score-log folders):
  python3 allocation_trainer/data_build/build_dataset.py
  python3 allocation_trainer/data_build/build_dataset.py --out custom/dir
  python3 allocation_trainer/data_build/build_dataset.py --min-gap 0.25
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from typing import Dict, List, Optional, Tuple

ALLOC_RX = re.compile(r"^iter_(\d+)_parallel_(\d+)$")
BRACE_KEY = "iter_1_parallel_{max_edit_steps}"


# Data sources to scan. Each entry describes how to find (proposer, taxonomy, prompts).
#   source_kind: "conceptmix" or "t2i"
#   folder_suffix: suffix portion of the top-level folder name. For conceptmix the
#                  prefix is "conceptmix_parallel_and_iterative_k={K}"; for t2i the
#                  prefix is "t2i_iterative_and_parallel".
#   proposer_tag: label recorded in output records
#
# NOTE: ConceptMix uses "_qwen_run_with_gemini_flash_proposer" but T2I uses
# "_qwen_run_gemini_flash_proposer" (no "_with"). That's why we track them separately.
DATA_SOURCES: List[dict] = [
    # ConceptMix (per-prompt concept count K in [1..7]).
    {
        "kind": "conceptmix",
        "folder_suffix": "_qwen_run_with_gemini_flash_proposer",
        "proposer": "gemini_flash",
    },
    {
        "kind": "conceptmix",
        "folder_suffix": "_qwen_run",
        "proposer": "gemini_2_5_pro",
    },
    # T2I-CompBench (benchmark-split: 3d_spatial_val, complex_val, numeracy_val, shape_val).
    {
        "kind": "t2i",
        "folder_suffix": "_qwen_run_gemini_flash_proposer",
        "proposer": "gemini_flash",
    },
    {
        "kind": "t2i",
        "folder_suffix": "_qwen_run",
        "proposer": "gemini_2_5_pro",
    },
]

T2I_BENCHES = ["3d_spatial_val", "complex_val", "numeracy_val", "shape_val"]


def _conceptmix_root(k: int, suffix: str) -> str:
    return f"conceptmix_parallel_and_iterative_k={k}{suffix}/conceptmix_k{k}"


def _t2i_root(suffix: str) -> str:
    return f"t2i_iterative_and_parallel{suffix}"


def load_config_json(path: str) -> Optional[dict]:
    if os.path.isfile(path):
        with open(path) as f:
            return json.load(f)
    return None


def load_prompt_text(
    container: str, prompt_dir: int, fallback_list: Optional[List[str]]
) -> Optional[str]:
    per_file = f"{container}/{prompt_dir}/prompt.json"
    if os.path.isfile(per_file):
        with open(per_file) as f:
            return json.load(f)
    if fallback_list is not None and 0 <= prompt_dir < len(fallback_list):
        return fallback_list[prompt_dir]
    return None


def parse_score_matrix(sw: dict, max_edit_steps: Optional[int]) -> Dict[Tuple[int, int], float]:
    """Return {(iter, par): score} from the struct_wise dict."""
    mat: Dict[Tuple[int, int], float] = {}
    for key, score in sw.items():
        if key == BRACE_KEY:
            if max_edit_steps is None:
                continue
            mat[(1, max_edit_steps)] = score
            continue
        m = ALLOC_RX.match(key)
        if not m:
            continue
        it, pa = int(m.group(1)), int(m.group(2))
        mat[(it, pa)] = score
    return mat


def _collect_from_container(
    container: str,
    proposer: str,
    k_concepts: Optional[int],
    benchmark: Optional[str],
    source_kind: str,
    top_folder: str,
) -> List[dict]:
    """Walk a single container (directly holds numeric prompt dirs) and produce records."""
    if not os.path.isdir(container):
        return []
    # Look for config.json at the container level OR its parent.
    cfg = load_config_json(f"{container}/config.json") or load_config_json(
        f"{os.path.dirname(container)}/config.json"
    ) or {}
    mes = cfg.get("number_max_edit_steps")

    fallback_list: Optional[List[str]] = None
    prp = f"{container}/previously_run_prompts.json"
    if os.path.isfile(prp):
        with open(prp) as f:
            fallback_list = json.load(f)

    records: List[dict] = []
    prompt_dirs = sorted(int(d) for d in os.listdir(container) if d.isdigit())
    for pd in prompt_dirs:
        sw_path = f"{container}/{pd}/struct_wise_sample_scores.json"
        if not os.path.isfile(sw_path):
            continue
        with open(sw_path) as f:
            sw = json.load(f)
        mat = parse_score_matrix(sw, mes)
        if not mat:
            continue
        text = load_prompt_text(container, pd, fallback_list)
        if text is None:
            continue
        by_budget: Dict[int, Dict[str, float]] = defaultdict(dict)
        for (it, pa), sc in mat.items():
            by_budget[it * pa][f"{it}i_{pa}p"] = float(sc)

        # Build a stable record id that is globally unique.
        if source_kind == "conceptmix":
            rid = f"{proposer}_cm_k{k_concepts}_p{pd}"
        else:
            rid = f"{proposer}_t2i_{benchmark}_p{pd}"

        records.append(
            {
                "record_id": rid,
                "proposer": proposer,
                "source_kind": source_kind,
                "source_folder": top_folder,
                "benchmark": benchmark,
                "k_concepts": k_concepts,
                "prompt_dir": pd,
                "max_edit_steps": mes,
                "prompt": text,
                "score_matrix": {
                    f"{it}i_{pa}p": float(sc) for (it, pa), sc in mat.items()
                },
                "by_budget": {
                    str(b): scores for b, scores in sorted(by_budget.items())
                },
            }
        )
    return records


def collect_records() -> List[dict]:
    """Unified record collector over ConceptMix + T2I sources, both proposer variants."""
    records: List[dict] = []
    for spec in DATA_SOURCES:
        suffix = spec["folder_suffix"]
        proposer = spec["proposer"]
        if spec["kind"] == "conceptmix":
            for k in range(1, 8):
                top = f"conceptmix_parallel_and_iterative_k={k}{suffix}"
                container = _conceptmix_root(k, suffix)
                records.extend(
                    _collect_from_container(
                        container,
                        proposer=proposer,
                        k_concepts=k,
                        benchmark=None,
                        source_kind="conceptmix",
                        top_folder=top,
                    )
                )
        elif spec["kind"] == "t2i":
            top = _t2i_root(suffix)
            for bench in T2I_BENCHES:
                container = f"{top}/{bench}"
                records.extend(
                    _collect_from_container(
                        container,
                        proposer=proposer,
                        k_concepts=None,
                        benchmark=bench,
                        source_kind="t2i",
                        top_folder=top,
                    )
                )
    return records


def _float_eq(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) <= tol


def build_sft(records: List[dict], min_alloc_per_budget: int = 2) -> List[dict]:
    """
    One SFT row per (record, budget) where >= min_alloc_per_budget allocations were scored.

    Each row describes the available allocations and which allocation(s) maximize score.
    Ties are preserved in `best_allocations`; the model can be trained against any one,
    or you can sample uniformly among ties.
    """
    rows: List[dict] = []
    for rec in records:
        for b_str, scores in rec["by_budget"].items():
            if len(scores) < min_alloc_per_budget:
                continue
            budget = int(b_str)
            options = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
            best_score = options[0][1]
            best_allocs = [a for a, s in options if _float_eq(s, best_score)]
            worst_score = options[-1][1]
            rows.append(
                {
                    "id": f"{rec['record_id']}_B{budget}",
                    "record_id": rec["record_id"],
                    "proposer": rec["proposer"],
                    "source_kind": rec.get("source_kind"),
                    "benchmark": rec.get("benchmark"),
                    "k_concepts": rec["k_concepts"],
                    "prompt": rec["prompt"],
                    "budget": budget,
                    "available_allocations": [a for a, _ in options],
                    "allocation_scores": {a: s for a, s in options},
                    "best_allocations": best_allocs,
                    "best_score": best_score,
                    "worst_score": worst_score,
                    "score_gap": best_score - worst_score,
                    "num_options": len(options),
                    "all_tied": _float_eq(best_score, worst_score),
                }
            )
    return rows


def _alloc_to_it_pa(a: str) -> Tuple[int, int]:
    m = re.match(r"^(\d+)i_(\d+)p$", a)
    assert m, f"bad alloc {a!r}"
    return int(m.group(1)), int(m.group(2))


def build_expanded_sft(
    records: List[dict],
    budget_bins: List[int],
    mode: str,
    min_candidates: int = 1,
) -> List[dict]:
    """
    Emit one row per (prompt, budget, best_config) where `best_config` is a tied-best
    allocation among the candidates allowed by `mode` at budget `B`.

    mode = "exact": candidates = {alloc : iter*par == B}
    mode = "cap":   candidates = {alloc : iter*par <= B}

    If multiple allocations tie for best score, each gets its own row so the SFT
    trainer sees every valid supervised target.

    `min_candidates` drops rows where fewer than this many allocations were scored
    for the prompt within the candidate set (default 1 -> keep rows with only one
    scored candidate, which just gives a degenerate "only option" label).
    """
    assert mode in {"exact", "cap"}
    rows: List[dict] = []
    for rec in records:
        matrix = rec["score_matrix"]  # {"Ni_Mp": score}
        for B in budget_bins:
            if mode == "exact":
                cands = {
                    a: s for a, s in matrix.items()
                    if (lambda it, pa: it * pa == B)(*_alloc_to_it_pa(a))
                }
            else:  # cap
                cands = {
                    a: s for a, s in matrix.items()
                    if (lambda it, pa: it * pa <= B)(*_alloc_to_it_pa(a))
                }
            if len(cands) < min_candidates:
                continue
            best_score = max(cands.values())
            best_allocs = sorted(a for a, s in cands.items() if _float_eq(s, best_score))
            worst_score = min(cands.values())
            num_cands = len(cands)
            for a in best_allocs:
                it, pa = _alloc_to_it_pa(a)
                rows.append(
                    {
                        "id": f"{rec['record_id']}_{mode}B{B}_{a}",
                        "record_id": rec["record_id"],
                        "proposer": rec["proposer"],
                        "source_kind": rec.get("source_kind"),
                        "benchmark": rec.get("benchmark"),
                        "k_concepts": rec["k_concepts"],
                        "prompt": rec["prompt"],
                        "budget": B,
                        "budget_mode": mode,              # "exact" or "cap"
                        "config": a,                      # e.g. "4i_2p"
                        "iter_steps": it,
                        "parallel_branches": pa,
                        "config_budget_used": it * pa,    # actual compute used by this config
                        "score": best_score,
                        "worst_score": worst_score,
                        "score_gap": best_score - worst_score,
                        "num_candidates": num_cands,
                        "num_tied_best": len(best_allocs),
                        "candidate_scores": cands,         # full {alloc: score} for the candidate set
                        "all_tied": _float_eq(best_score, worst_score),
                    }
                )
    return rows


def build_dpo(records: List[dict], min_gap: float = 0.25) -> List[dict]:
    """
    For each (record, budget) with >=2 allocations, emit one (chosen, rejected) pair
    per ordered allocation pair whose score gap >= min_gap.
    """
    pairs: List[dict] = []
    for rec in records:
        for b_str, scores in rec["by_budget"].items():
            if len(scores) < 2:
                continue
            budget = int(b_str)
            items = list(scores.items())
            for (a1, s1), (a2, s2) in combinations(items, 2):
                if _float_eq(s1, s2):
                    continue
                if abs(s1 - s2) < min_gap:
                    continue
                if s1 > s2:
                    chosen, chosen_s, rejected, rejected_s = a1, s1, a2, s2
                else:
                    chosen, chosen_s, rejected, rejected_s = a2, s2, a1, s1
                pairs.append(
                    {
                        "id": f"{rec['record_id']}_B{budget}_{chosen}_vs_{rejected}",
                        "record_id": rec["record_id"],
                        "proposer": rec["proposer"],
                        "source_kind": rec.get("source_kind"),
                        "benchmark": rec.get("benchmark"),
                        "k_concepts": rec["k_concepts"],
                        "prompt": rec["prompt"],
                        "budget": budget,
                        "chosen": chosen,
                        "chosen_score": chosen_s,
                        "rejected": rejected,
                        "rejected_score": rejected_s,
                        "score_gap": chosen_s - rejected_s,
                    }
                )
    return pairs


def build_rl_rollouts(records: List[dict], min_alloc_per_budget: int = 2) -> List[dict]:
    """
    Training examples for RL: each row is a (prompt, budget) environment that can hand
    out a reward for any action the policy proposes. We give the policy the valid action
    list plus the full reward table.
    """
    rows: List[dict] = []
    for rec in records:
        for b_str, scores in rec["by_budget"].items():
            if len(scores) < min_alloc_per_budget:
                continue
            budget = int(b_str)
            rows.append(
                {
                    "id": f"{rec['record_id']}_B{budget}",
                    "record_id": rec["record_id"],
                    "proposer": rec["proposer"],
                    "source_kind": rec.get("source_kind"),
                    "benchmark": rec.get("benchmark"),
                    "k_concepts": rec["k_concepts"],
                    "prompt": rec["prompt"],
                    "budget": budget,
                    "valid_actions": sorted(scores.keys()),
                    "rewards": scores,   # full {action: reward} table for offline / off-policy RL
                    "max_reward": max(scores.values()),
                    "min_reward": min(scores.values()),
                }
            )
    return rows


def write_jsonl(path: str, rows: List[dict]) -> None:
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_stats(
    path: str, records, sft, dpo, rl, sft_exact=None, sft_cap=None
) -> None:
    # k_concepts may be None (T2I sources). Separate them for clean display.
    by_k = Counter(r["k_concepts"] for r in records if r["k_concepts"] is not None)
    k_none_count = sum(1 for r in records if r["k_concepts"] is None)
    by_proposer = Counter(r["proposer"] for r in records)
    by_proposer_k = Counter(
        (r["proposer"], r["k_concepts"])
        for r in records
        if r["k_concepts"] is not None
    )
    by_source = Counter(r.get("source_kind") for r in records)
    by_benchmark = Counter(
        (r.get("source_kind"), r.get("benchmark"))
        for r in records
        if r.get("benchmark")
    )
    budgets_all = Counter()
    budgets_per_k: Dict[Optional[int], Counter] = defaultdict(Counter)
    for r in records:
        for b in r["by_budget"]:
            budgets_all[int(b)] += 1
            budgets_per_k[r["k_concepts"]][int(b)] += 1

    sft_per_budget = Counter(r["budget"] for r in sft)
    dpo_per_budget = Counter(r["budget"] for r in dpo)
    rl_per_budget = Counter(r["budget"] for r in rl)

    unique_allocs = Counter()
    for r in records:
        for key in r["score_matrix"]:
            unique_allocs[key] += 1

    ks_sorted = sorted(by_k)

    with open(path, "w") as f:
        f.write("# Allocation RL dataset stats\n\n")

        f.write("## Record counts per proposer\n\n")
        for p, n in by_proposer.most_common():
            f.write(f"- proposer={p}: {n} records\n")
        f.write(f"\nTotal records: {sum(by_proposer.values())}\n\n")

        f.write("## Record counts per source_kind\n\n")
        for s, n in by_source.most_common():
            f.write(f"- source_kind={s}: {n} records\n")
        f.write(f"\nT2I benchmarks breakdown:\n")
        for (s, b), n in sorted(by_benchmark.items()):
            f.write(f"- {s}/{b}: {n}\n")

        f.write("\n## ConceptMix records by (proposer, k)\n\n")
        if ks_sorted:
            f.write("| proposer | " + " | ".join(f"k={k}" for k in ks_sorted) + " | total |\n")
            f.write("|---|" + "|".join("---:" for _ in ks_sorted) + "|---:|\n")
            for p in sorted(by_proposer):
                row = [p]
                tot = 0
                for k in ks_sorted:
                    n = by_proposer_k.get((p, k), 0)
                    row.append(str(n))
                    tot += n
                row.append(str(tot))
                f.write("| " + " | ".join(row) + " |\n")
        if k_none_count:
            f.write(f"\n(T2I records with no k_concepts: {k_none_count})\n")

        f.write("\n## Budget presence (records having >=1 scored allocation at budget)\n\n")
        if ks_sorted:
            cols = ["cm_k=" + str(k) for k in ks_sorted] + ["t2i"]
            f.write("| budget | total | " + " | ".join(cols) + " |\n")
            f.write(
                "|---:|---:|" + "|".join("---:" for _ in cols) + "|\n"
            )
            for b in sorted(budgets_all):
                row = [str(b), str(budgets_all[b])]
                for k in ks_sorted:
                    row.append(str(budgets_per_k[k][b]))
                row.append(str(budgets_per_k[None][b]))
                f.write("| " + " | ".join(row) + " |\n")

        f.write("\n## SFT rows per budget (legacy, min 2 allocations, ties kept in a list)\n\n")
        for b in sorted(sft_per_budget):
            f.write(f"- B={b}: {sft_per_budget[b]}\n")
        f.write(f"\nTotal legacy SFT rows: {len(sft)}\n")

        if sft_exact is not None:
            exact_per_budget = Counter(r["budget"] for r in sft_exact)
            exact_per_proposer = Counter(r["proposer"] for r in sft_exact)
            exact_per_source = Counter(r.get("source_kind") for r in sft_exact)
            f.write("\n## SFT (exact budget, ties expanded to separate rows)\n\n")
            for b in sorted(exact_per_budget):
                f.write(f"- B={b}: {exact_per_budget[b]}\n")
            f.write(f"\nBy proposer:    {dict(exact_per_proposer)}\n")
            f.write(f"By source_kind: {dict(exact_per_source)}\n")
            f.write(f"Total exact-budget SFT rows: {len(sft_exact)}\n")

        if sft_cap is not None:
            cap_per_budget = Counter(r["budget"] for r in sft_cap)
            cap_per_proposer = Counter(r["proposer"] for r in sft_cap)
            cap_per_source = Counter(r.get("source_kind") for r in sft_cap)
            f.write("\n## SFT (capped budget <=B, ties expanded to separate rows)\n\n")
            for b in sorted(cap_per_budget):
                f.write(f"- B<={b}: {cap_per_budget[b]}\n")
            f.write(f"\nBy proposer:    {dict(cap_per_proposer)}\n")
            f.write(f"By source_kind: {dict(cap_per_source)}\n")
            f.write(f"Total cap-budget SFT rows: {len(sft_cap)}\n")

        f.write("\n## DPO pairs per budget (min gap 0.25)\n\n")
        for b in sorted(dpo_per_budget):
            f.write(f"- B={b}: {dpo_per_budget[b]}\n")
        f.write(f"\nTotal DPO pairs: {len(dpo)}\n")

        f.write("\n## RL rollouts per budget\n\n")
        for b in sorted(rl_per_budget):
            f.write(f"- B={b}: {rl_per_budget[b]}\n")
        f.write(f"\nTotal RL rows: {len(rl)}\n")

        f.write("\n## Allocation frequency across all records\n\n")
        for a, n in unique_allocs.most_common():
            m = re.match(r"^(\d+)i_(\d+)p$", a)
            if m:
                it, pa = int(m.group(1)), int(m.group(2))
                f.write(f"- {a} (budget={it*pa}): {n}\n")


def write_readme(path: str) -> None:
    with open(path, "w") as f:
        f.write(
            """# Allocation RL dataset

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

- `sft_train.jsonl` / `sft_val.jsonl` — prompt-level split made from
  `sft_exact_budget.jsonl`; training is budget-balanced with upsampling by
  default and tied-best labels remain expanded as separate SFT examples.

- `rl_train.jsonl` / `rl_val.jsonl` — prompt-level split collapsed to one
  reward environment per unique prompt/budget/reward table. `rl_train` is
  budget-balanced separately for GRPO.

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
"""
        )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="allocation_trainer/data")
    ap.add_argument("--min-gap", type=float, default=0.25, help="DPO min score gap")
    ap.add_argument(
        "--min-alloc-per-budget",
        type=int,
        default=2,
        help="skip SFT/RL rows where fewer than this many allocations were scored",
    )
    ap.add_argument(
        "--budget-bins",
        type=int,
        nargs="+",
        default=[2, 4, 8, 16],
        help="budget bins to generate expanded SFT rows for",
    )
    ap.add_argument(
        "--min-candidates",
        type=int,
        default=2,
        help="min #scored allocations in the candidate set for expanded SFT rows",
    )
    ap.add_argument(
        "--proposer",
        nargs="+",
        default=None,
        help="restrict to specific proposer tags (e.g. gemini_flash, none); default: all",
    )
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)

    records = collect_records()
    if args.proposer:
        allow = set(args.proposer)
        records = [r for r in records if r["proposer"] in allow]
    print(
        f"Collected {len(records)} (proposer, k, prompt) records "
        f"[proposers: {sorted(set(r['proposer'] for r in records))}]"
    )

    sft = build_sft(records, min_alloc_per_budget=args.min_alloc_per_budget)
    sft_exact = build_expanded_sft(
        records, args.budget_bins, mode="exact", min_candidates=args.min_candidates
    )
    sft_cap = build_expanded_sft(
        records, args.budget_bins, mode="cap", min_candidates=args.min_candidates
    )
    dpo = build_dpo(records, min_gap=args.min_gap)
    rl = build_rl_rollouts(records, min_alloc_per_budget=args.min_alloc_per_budget)

    write_jsonl(os.path.join(args.out, "records.jsonl"), records)
    write_jsonl(os.path.join(args.out, "sft_allocation.jsonl"), sft)
    write_jsonl(os.path.join(args.out, "sft_exact_budget.jsonl"), sft_exact)
    write_jsonl(os.path.join(args.out, "sft_cap_budget.jsonl"), sft_cap)
    write_jsonl(os.path.join(args.out, "dpo_pairs.jsonl"), dpo)
    write_jsonl(os.path.join(args.out, "rl_rollouts.jsonl"), rl)
    write_stats(
        os.path.join(args.out, "stats.md"),
        records,
        sft,
        dpo,
        rl,
        sft_exact=sft_exact,
        sft_cap=sft_cap,
    )
    write_readme(os.path.join(args.out, "README.md"))

    print(f"records.jsonl         -> {len(records)} rows")
    print(f"sft_allocation.jsonl  -> {len(sft)} rows (legacy, ties kept in list)")
    print(f"sft_exact_budget.jsonl-> {len(sft_exact)} rows (iter*par == B, ties expanded)")
    print(f"sft_cap_budget.jsonl  -> {len(sft_cap)} rows (iter*par <= B, ties expanded)")
    print(f"dpo_pairs.jsonl       -> {len(dpo)} pairs")
    print(f"rl_rollouts.jsonl     -> {len(rl)} rows")
    print(f"stats                 -> {args.out}/stats.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
