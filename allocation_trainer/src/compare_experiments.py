#!/usr/bin/env python3
"""
Produce a side-by-side comparison of val metrics across allocation experiments.

Usage:
  python3 sft/compare_experiments.py
  python3 sft/compare_experiments.py --plot            # write PNG via matplotlib
  python3 sft/compare_experiments.py --runs-dir sft/runs
"""
from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List


EXPERIMENTS = [
    ("sft_only",         "sft_only"),
    ("rl_only",          "rl_only"),
    ("sft_warmup(exp3)", "sft_cold_then_rl/sft_warmup"),
    ("rl_after_sft",     "sft_cold_then_rl/rl"),
    ("sft_signal_only",  "sft_signal_only"),
]


def read_val(path: str) -> List[dict]:
    p = os.path.join(path, "val_metrics.jsonl")
    if not os.path.isfile(p):
        return []
    out = []
    with open(p) as f:
        for line in f:
            out.append(json.loads(line))
    return out


def summary_row(name: str, hist: List[dict]) -> Dict[str, str]:
    if not hist:
        return {"experiment": name, "status": "NO DATA", "num_evals": 0}
    last = hist[-1]
    best_tied = max(
        (h.get("val_tied_best_acc", 0.0) for h in hist), default=0.0
    )
    best_exact = max(
        (h.get("val_exact_match", 0.0) for h in hist), default=0.0
    )
    best_reward = max(
        (h.get("val_mean_reward", 0.0) for h in hist), default=0.0
    )
    return {
        "experiment": name,
        "status": "OK",
        "last_step": last.get("global_step"),
        "last_tied": f"{last.get('val_tied_best_acc', 0.0):.3f}",
        "last_env_tied": f"{last.get('val_env_tied_best_acc', 0.0):.3f}",
        "last_exact": f"{last.get('val_exact_match', 0.0):.3f}",
        "last_reward": f"{last.get('val_mean_reward', 0.0):.3f}",
        "last_env_reward": f"{last.get('val_env_mean_reward', 0.0):.3f}",
        "last_valid": f"{last.get('val_budget_valid', 0.0):.3f}",
        "best_tied": f"{best_tied:.3f}",
        "best_exact": f"{best_exact:.3f}",
        "best_reward": f"{best_reward:.3f}",
        "num_evals": len(hist),
    }


def _format_table(rows: List[dict], cols: List[str]) -> str:
    widths = {c: max(len(c), max((len(str(r.get(c, ""))) for r in rows), default=0)) for c in cols}
    header = " | ".join(c.ljust(widths[c]) for c in cols)
    sep = "-+-".join("-" * widths[c] for c in cols)
    lines = [header, sep]
    for r in rows:
        lines.append(" | ".join(str(r.get(c, "")).ljust(widths[c]) for c in cols))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()

    rows = []
    histories = {}
    for label, sub in EXPERIMENTS:
        path = os.path.join(args.runs_dir, sub)
        hist = read_val(path)
        histories[label] = hist
        rows.append(summary_row(label, hist))

    cols = [
        "experiment",
        "status",
        "num_evals",
        "last_step",
        "last_tied",
        "last_env_tied",
        "last_exact",
        "last_reward",
        "last_env_reward",
        "last_valid",
        "best_tied",
        "best_exact",
        "best_reward",
    ]
    print(_format_table(rows, cols))

    if args.plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except Exception as e:
            print(f"[plot] matplotlib unavailable: {e}")
            return

        fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharex=False)
        metrics = [
            ("val_tied_best_acc", "tied-best accuracy"),
            ("val_mean_reward", "mean reward"),
            ("val_exact_match", "exact match"),
        ]
        for ax, (metric, title) in zip(axes, metrics):
            for label, hist in histories.items():
                if not hist:
                    continue
                xs = [h.get("global_step", 0) for h in hist]
                ys = [h.get(metric, 0.0) for h in hist]
                ax.plot(xs, ys, marker="o", label=label)
            ax.set_title(title)
            ax.set_xlabel("step")
            ax.set_ylim(0, 1)
            ax.grid(True, alpha=0.3)
            ax.legend(loc="lower right", fontsize=8)
        fig.tight_layout()
        out = os.path.join(args.runs_dir, "comparison.png")
        fig.savefig(out, dpi=130)
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
