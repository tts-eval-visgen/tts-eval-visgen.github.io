#!/usr/bin/env python3
"""
Reconstruct the per-prompt `struct_wise_sample_scores.json` files from the
cumulative `iter_parallel_scores.json` that is updated prompt-by-prompt.

Works for both data layouts:
  A) conceptmix_parallel_and_iterative_k=K[_qwen_run...]/conceptmix_kK/<pid>/
  B) t2i_iterative_and_parallel_qwen_run[_gemini_flash_proposer]/<bench>/<pid>/

For each <pid> with iter_parallel_scores.json, we compute per-key:
    delta_num_samples = ip_p[key].num_samples - ip_{p-1}[key].num_samples
    delta_score_sum   = ip_p[key].score_sum   - ip_{p-1}[key].score_sum
If delta_num_samples > 0:
    struct_wise[key] = delta_score_sum / delta_num_samples
Keys with delta_num_samples == 0 are omitted (the run didn't hit them for this prompt).
If a prompt dir is missing iter_parallel (the "seed state" for the first prompt of a run)
we reset continuity: the next prompt with data starts a fresh accumulation (no prev state).

Validated against 907 ground-truth struct_wise files across k=1..5 (zero mismatches).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Dict, Iterable, List, Optional

EPS = 1e-9


def _score_dirs(folder: str) -> List[str]:
    """Return every directory beneath `folder` that *directly* contains numeric prompt dirs."""
    out: List[str] = []
    for dirpath, dirnames, _ in os.walk(folder):
        numeric_children = [d for d in dirnames if d.isdigit()]
        if len(numeric_children) >= 3:
            out.append(dirpath)
    return out


def reconstruct_one(container: str, dry_run: bool = False, overwrite: bool = False) -> dict:
    """Process a single container that directly contains numeric prompt dirs."""
    prompts = sorted(int(d) for d in os.listdir(container) if d.isdigit())
    stats = {
        "container": container,
        "total_prompts": len(prompts),
        "written": 0,
        "already_present": 0,
        "skipped_no_iter_parallel": 0,
        "mismatches_vs_existing": 0,
    }
    prev_ip: Optional[Dict[str, dict]] = None
    for pid in prompts:
        ip_path = f"{container}/{pid}/iter_parallel_scores.json"
        sw_path = f"{container}/{pid}/struct_wise_sample_scores.json"
        if not os.path.isfile(ip_path):
            stats["skipped_no_iter_parallel"] += 1
            prev_ip = None
            continue
        with open(ip_path) as f:
            ip = json.load(f)
        recon: Dict[str, float] = {}
        for key, v in ip.items():
            prev_v = (prev_ip or {}).get(key, {"score_sum": 0.0, "num_samples": 0})
            dn = v.get("num_samples", 0) - prev_v.get("num_samples", 0)
            ds = v.get("score_sum", 0.0) - prev_v.get("score_sum", 0.0)
            if dn > 0:
                recon[key] = ds / dn
        if os.path.isfile(sw_path):
            stats["already_present"] += 1
            if overwrite:
                if not dry_run:
                    with open(sw_path, "w") as f:
                        json.dump(recon, f, indent=4)
                stats["written"] += 1
            else:
                try:
                    with open(sw_path) as f:
                        existing = json.load(f)
                    if set(existing) != set(recon) or any(
                        abs(existing[k] - recon[k]) > EPS for k in existing
                    ):
                        stats["mismatches_vs_existing"] += 1
                except Exception:
                    stats["mismatches_vs_existing"] += 1
        else:
            if not dry_run:
                with open(sw_path, "w") as f:
                    json.dump(recon, f, indent=4)
            stats["written"] += 1
        prev_ip = ip
    return stats


def iter_targets(folders: Iterable[str]) -> List[str]:
    """Expand each top-level folder into its containers (dirs with numeric prompt dirs)."""
    targets: List[str] = []
    for top in folders:
        if not os.path.isdir(top):
            print(f"[skip] not a dir: {top}")
            continue
        # Case A: top itself contains a child named "conceptmix_kK" that holds the prompts.
        # Case B: top contains sub-benchmarks (complex_val, numeracy_val, ...) that hold the prompts.
        # We just detect by walking.
        containers = _score_dirs(top)
        if not containers:
            # Maybe the top itself is the container (e.g. already pointing at conceptmix_k6/).
            numeric_children = [d for d in os.listdir(top) if d.isdigit()]
            if numeric_children:
                containers = [top]
        targets.extend(containers)
    return sorted(set(targets))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "folders",
        nargs="*",
        help="Top-level folders to process. Default: auto-discover known qwen folders.",
    )
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    if args.folders:
        folders = args.folders
    else:
        # auto-discover
        folders = []
        for d in sorted(os.listdir(".")):
            if not os.path.isdir(d):
                continue
            if d.startswith("conceptmix_parallel_and_iterative_k=") and "_qwen_run" in d:
                folders.append(d)
            elif d.startswith("t2i_iterative_and_parallel_qwen_run"):
                folders.append(d)

    if not folders:
        print("No folders to process.")
        return 0

    targets = iter_targets(folders)
    print(f"Found {len(targets)} container(s):")
    for t in targets:
        print(f"  - {t}")

    total_written = 0
    total_mismatches = 0
    for t in targets:
        s = reconstruct_one(t, dry_run=args.dry_run, overwrite=args.overwrite)
        total_written += s["written"]
        total_mismatches += s["mismatches_vs_existing"]
        print(s)

    print(f"\nTotal: written={total_written} mismatches={total_mismatches}")
    return 0 if total_mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
