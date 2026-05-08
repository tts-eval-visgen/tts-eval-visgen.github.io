from __future__ import annotations

import argparse
import csv
import json
import math
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


RUN_DIR_RE = re.compile(r"^(?P<prefix>budget6)_k(?P<k>\d+)_i(?P<idx>\d+)_(?P<ts>\d{8}_\d{6})_")
DEFAULT_STRATEGIES = ("sampler_depth", "parallel_sampling", "hybrid_breadth_depth", "step_by_step")


@dataclass(frozen=True)
class RunKey:
    k: int
    idx: int


@dataclass(frozen=True)
class RunPick:
    key: RunKey
    ts: str
    run_dir: Path


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _safe_float(x: Any) -> float | None:
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x))
    except Exception:
        return None


def _mean(xs: Iterable[float]) -> float | None:
    xs = list(xs)
    if not xs:
        return None
    return sum(xs) / len(xs)


def _std(xs: Iterable[float]) -> float | None:
    xs = list(xs)
    if len(xs) < 2:
        return None
    mu = sum(xs) / len(xs)
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1))


def _discover_latest_runs(runs_root: Path, prefix: str) -> list[RunPick]:
    candidates: dict[RunKey, RunPick] = {}
    for run_dir in sorted(runs_root.glob(f"{prefix}_k*_i*_*")):
        if not run_dir.is_dir():
            continue
        m = RUN_DIR_RE.match(run_dir.name)
        if not m:
            continue
        k = int(m.group("k"))
        idx = int(m.group("idx"))
        ts = m.group("ts")
        key = RunKey(k=k, idx=idx)
        pick = RunPick(key=key, ts=ts, run_dir=run_dir)
        prev = candidates.get(key)
        if prev is None or pick.ts > prev.ts:
            candidates[key] = pick
    return sorted(candidates.values(), key=lambda p: (p.key.k, p.key.idx))


def _load_strategy_summary(run_dir: Path, strategy: str) -> dict[str, Any] | None:
    path = run_dir / "strategies" / strategy / "strategy_summary.json"
    if not path.exists():
        return None
    return _read_json(path)


def _load_prompt_and_questions(run_dir: Path) -> tuple[str | None, list[str] | None]:
    summary_path = run_dir / "summary.json"
    if summary_path.exists():
        s = _read_json(summary_path)
        prompt = s.get("prompt")
        questions = s.get("questions")
        if isinstance(prompt, str) and isinstance(questions, list):
            return prompt, [q for q in questions if isinstance(q, str)]
        if isinstance(prompt, str):
            return prompt, None
    config_path = run_dir / "config.json"
    if config_path.exists():
        c = _read_json(config_path)
        prompt = c.get("prompt")
        if isinstance(prompt, str):
            return prompt, None
    return None, None


def _build_rows(
    picks: list[RunPick],
    strategies: tuple[str, ...],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for pick in picks:
        prompt, questions = _load_prompt_and_questions(pick.run_dir)
        for strategy in strategies:
            s = _load_strategy_summary(pick.run_dir, strategy)
            row: dict[str, Any] = {
                "k": pick.key.k,
                "prompt_idx": pick.key.idx,
                "run_ts": pick.ts,
                "run_dir": str(pick.run_dir),
                "strategy": strategy,
                "has_strategy_summary": s is not None,
                "prompt": prompt,
                "num_questions": len(questions) if questions is not None else None,
                "final_score": _safe_float(s.get("final_score")) if s else None,
                "final_image": s.get("final_image") if s else None,
                "elapsed_sec": _safe_float(s.get("elapsed_sec")) if s else None,
            }
            rows.append(row)
    return rows


def _compute_stats(rows: list[dict[str, Any]], strategies: tuple[str, ...]) -> dict[str, Any]:
    by_strategy: dict[str, list[float]] = defaultdict(list)
    by_strategy_by_k: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    completeness: dict[str, int] = defaultdict(int)

    by_prompt: dict[tuple[int, int], dict[str, float]] = defaultdict(dict)
    for r in rows:
        s = r["strategy"]
        score = r.get("final_score")
        if isinstance(score, (int, float)):
            completeness[s] += 1
            by_strategy[s].append(float(score))
            by_strategy_by_k[s][int(r["k"])].append(float(score))
            by_prompt[(int(r["k"]), int(r["prompt_idx"]))][s] = float(score)

    win_counts: dict[str, float] = {s: 0.0 for s in strategies}
    tie_counts: dict[str, float] = {s: 0.0 for s in strategies}
    evaluated_prompts = 0
    for _, prompt_scores in by_prompt.items():
        available = {s: v for s, v in prompt_scores.items() if s in strategies}
        if len(available) < 2:
            continue
        evaluated_prompts += 1
        best = max(available.values())
        winners = [s for s, v in available.items() if v == best]
        if len(winners) == 1:
            win_counts[winners[0]] += 1.0
        else:
            for w in winners:
                tie_counts[w] += 1.0 / len(winners)

    def strat_summary(scores: list[float]) -> dict[str, Any]:
        return {
            "n": len(scores),
            "mean": _mean(scores),
            "std": _std(scores),
            "pct_perfect": (sum(1 for x in scores if x == 1.0) / len(scores)) if scores else None,
        }

    stats: dict[str, Any] = {
        "evaluated_prompts_for_wins": evaluated_prompts,
        "per_strategy": {},
        "per_strategy_by_k": {},
        "win_counts": win_counts,
        "tie_split_counts": tie_counts,
        "strategy_summary_files_found": dict(completeness),
    }

    for s in strategies:
        stats["per_strategy"][s] = strat_summary(by_strategy.get(s, []))
        stats["per_strategy_by_k"][s] = {
            str(k): strat_summary(vals) for k, vals in sorted(by_strategy_by_k.get(s, {}).items())
        }
    return stats


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "k",
        "prompt_idx",
        "run_ts",
        "run_dir",
        "strategy",
        "has_strategy_summary",
        "final_score",
        "final_image",
        "elapsed_sec",
        "num_questions",
        "prompt",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fieldnames})


def _maybe_make_plot(out_png: Path, rows: list[dict[str, Any]], strategies: tuple[str, ...]) -> bool:
    try:
        import matplotlib.pyplot as plt  # type: ignore
    except Exception:
        return False

    by_s: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        s = r["strategy"]
        score = r.get("final_score")
        if s in strategies and isinstance(score, (int, float)):
            by_s[s].append(float(score))

    labels = list(strategies)
    means = [(sum(by_s[s]) / len(by_s[s])) if by_s[s] else 0.0 for s in labels]
    ns = [len(by_s[s]) for s in labels]
    sems = [(_std(by_s[s]) / math.sqrt(len(by_s[s]))) if len(by_s[s]) > 1 else 0.0 for s in labels]

    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, 4.5))
    xs = range(len(labels))
    plt.bar(xs, means, yerr=sems, capsize=4)
    plt.xticks(list(xs), labels, rotation=20, ha="right")
    plt.ylim(0.0, 1.05)
    plt.ylabel("final_score (mean ± SEM)")
    plt.title(f"Budget6 comparison (n per bar: {ns})")
    plt.tight_layout()
    plt.savefig(out_png)
    plt.close()
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggregate budget6 run results from tt_eval_runs/ folders.")
    parser.add_argument("--runs-root", default="tt_eval_main/tt_eval_runs")
    parser.add_argument("--prefix", default="budget6")
    parser.add_argument(
        "--strategies",
        default=",".join(DEFAULT_STRATEGIES),
        help="Comma-separated strategies to aggregate (must match folder names under strategies/).",
    )
    parser.add_argument("--out-dir", default="tt_eval_main/tt_eval_runs/_aggregates")
    parser.add_argument("--tag", default=None, help="Optional tag appended to output filenames.")
    parser.add_argument("--plot", action="store_true", help="Also write a simple plot PNG if matplotlib is available.")
    args = parser.parse_args()

    runs_root = Path(args.runs_root)
    prefix = str(args.prefix).strip()
    strategies = tuple(s.strip() for s in str(args.strategies).split(",") if s.strip())
    if not strategies:
        raise SystemExit("No strategies provided.")

    picks = _discover_latest_runs(runs_root, prefix)
    rows = _build_rows(picks, strategies)
    stats = _compute_stats(rows, strategies)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    tag = f"_{args.tag}" if args.tag else ""
    base = Path(args.out_dir) / f"{prefix}_aggregate_{stamp}{tag}"
    out_json = base.with_suffix(".json")
    out_csv = base.with_suffix(".csv")
    out_png = base.with_suffix(".png")

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(
        json.dumps(
            {
                "runs_root": str(runs_root),
                "prefix": prefix,
                "strategies": list(strategies),
                "num_prompts_found": len(picks),
                "num_rows": len(rows),
                "stats": stats,
                "rows": rows,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    _write_csv(out_csv, rows)
    plotted = _maybe_make_plot(out_png, rows, strategies) if args.plot else False

    print(
        json.dumps(
            {
                "picked_run_dirs": len(picks),
                "rows": len(rows),
                "out_json": str(out_json),
                "out_csv": str(out_csv),
                "out_png": str(out_png) if (args.plot and plotted) else None,
                "plotted": bool(args.plot and plotted),
                "strategies": list(strategies),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

