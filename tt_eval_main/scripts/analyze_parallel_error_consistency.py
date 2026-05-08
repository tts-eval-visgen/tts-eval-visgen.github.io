"""Analyze how consistently the same question fails across parallel samples.

For each prompt in the Qwen budget6 run, looks at parallel_sampling results
(6 candidates) and counts how many candidates fail each question. Then
aggregates across all prompts to show:

1. Per-prompt: distribution of "error consistency" — how many candidates
   fail the same question (2/6, 3/6, ..., 6/6)
2. Overall: fraction of failed questions that are "hard" (fail in many
   candidates) vs "easy" (fail in only 1-2 candidates)

This helps answer: are errors mostly due to the model consistently failing
certain questions, or is it random noise across samples?
"""

import json
import glob
import os
from collections import Counter, defaultdict

BASE = os.environ.get("TT_EVAL_RUNS", "tt_eval_main/tt_eval_runs")


def latest_run_dirs():
    """Find latest run dir per (k, prompt_idx) pair."""
    by_key = defaultdict(list)
    for d in glob.glob(os.path.join(BASE, "budget6_k*")):
        name = os.path.basename(d)
        parts = name.split("_")
        k_str = parts[1]
        idx_str = parts[2]
        by_key[(k_str, idx_str)].append(d)
    latest = {}
    for key, dirs in by_key.items():
        latest[key] = sorted(dirs)[-1]
    return latest


def analyze():
    run_dirs = latest_run_dirs()

    # Aggregated stats
    # For each question that fails in at least 1 candidate, how many candidates does it fail in?
    fail_count_distribution = Counter()  # fail_count -> number of (prompt, question) pairs
    total_questions_seen = 0
    total_prompts_with_data = 0
    prompts_with_any_failure = 0

    # Per-k stats
    per_k_fail_dist = defaultdict(lambda: Counter())

    for (k_str, idx_str), run_dir in sorted(run_dirs.items()):
        summary_path = os.path.join(run_dir, "strategies", "parallel_sampling", "strategy_summary.json")
        if not os.path.exists(summary_path):
            continue

        with open(summary_path) as f:
            summary = json.load(f)

        candidates = summary.get("candidate_records", [])
        if not candidates:
            continue

        num_candidates = len(candidates)
        total_prompts_with_data += 1
        k = int(k_str.replace("k", ""))

        # Build question -> list of scores across candidates
        question_scores = defaultdict(list)
        for cand in candidates:
            checks = cand.get("test_time_verification", {}).get("checks", [])
            for check in checks:
                q = check["question"]
                score = check.get("score", 0)
                question_scores[q].append(score)

        prompt_has_failure = False
        for q, scores in question_scores.items():
            total_questions_seen += 1
            num_fail = sum(1 for s in scores if s == 0)
            if num_fail > 0:
                prompt_has_failure = True
                fail_count_distribution[num_fail] += 1
                per_k_fail_dist[k][num_fail] += 1

        if prompt_has_failure:
            prompts_with_any_failure += 1

    # Print results
    print("=" * 70)
    print("PARALLEL SAMPLING ERROR CONSISTENCY ANALYSIS (Qwen budget6)")
    print("=" * 70)
    print(f"\nTotal prompts with parallel_sampling data: {total_prompts_with_data}")
    print(f"Prompts with at least one failed question: {prompts_with_any_failure}")
    print(f"Total unique (prompt, question) pairs seen: {total_questions_seen}")
    print()

    total_failed_questions = sum(fail_count_distribution.values())
    print(f"Questions that fail in at least 1 candidate: {total_failed_questions}")
    print()

    print("Distribution: how many candidates fail the same question?")
    print("-" * 55)
    print(f"{'Candidates failing':>20s}  {'Count':>8s}  {'% of failed Qs':>14s}")
    print("-" * 55)
    for n_fail in sorted(fail_count_distribution.keys()):
        count = fail_count_distribution[n_fail]
        pct = 100.0 * count / total_failed_questions if total_failed_questions else 0
        print(f"  {n_fail:>2d} / 6 candidates    {count:>6d}    {pct:>10.1f}%")
    print("-" * 55)

    # Summarize: "easy" (1-2 fail) vs "hard" (3+ fail) vs "universal" (all 6 fail)
    easy = sum(fail_count_distribution[i] for i in range(1, 3))
    hard = sum(fail_count_distribution[i] for i in range(3, 6))
    universal = fail_count_distribution.get(6, 0)
    print()
    print("Summary buckets:")
    if total_failed_questions:
        print(f"  Easy errors  (1-2/6 fail): {easy:>5d}  ({100*easy/total_failed_questions:.1f}%)")
        print(f"  Hard errors  (3-5/6 fail): {hard:>5d}  ({100*hard/total_failed_questions:.1f}%)")
        print(f"  Universal    (6/6 fail):   {universal:>5d}  ({100*universal/total_failed_questions:.1f}%)")

    # Per-k breakdown
    print()
    print("=" * 70)
    print("PER-K BREAKDOWN")
    print("=" * 70)
    for k in sorted(per_k_fail_dist.keys()):
        dist = per_k_fail_dist[k]
        total_k = sum(dist.values())
        print(f"\n  k={k} ({total_k} failed questions):")
        for n_fail in sorted(dist.keys()):
            count = dist[n_fail]
            pct = 100.0 * count / total_k if total_k else 0
            print(f"    {n_fail}/6 candidates fail: {count:>4d}  ({pct:>5.1f}%)")
        easy_k = sum(dist[i] for i in range(1, 3) if i in dist)
        hard_k = sum(dist[i] for i in range(3, 6) if i in dist)
        univ_k = dist.get(6, 0)
        print(f"    => easy(1-2): {easy_k}, hard(3-5): {hard_k}, universal(6/6): {univ_k}")


if __name__ == "__main__":
    analyze()
