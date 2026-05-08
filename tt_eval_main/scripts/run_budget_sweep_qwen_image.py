"""Budget sweep for Qwen-Image: parallel vs iterative vs fixed/adaptive hybrid.

For each selected prompt and B in {2,4,8,16}, this runner evaluates:
- parallel: best-of-B independent generations
- iterative: one stream with B visual steps
- fixed_hybrid: 2 parallel streams x (B/2 visual steps), with B=2 reducing to 2x1
- adaptive_hybrid: Qwen3.5+LoRA predicts Ni_Mp, then runs M streams x N visual steps

The adaptive allocation model is loaded once, all prompt/budget predictions are
written before image evaluation starts, and then the model is released.
"""

from __future__ import annotations

import argparse
import csv
import gc
import json
import random
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPO_ROOT / "tt_eval_main" / "run_tt_eval.py"
DEFAULT_CONCEPTMIX_DIR = REPO_ROOT / "prompts" / "conceptmix"

DEFAULT_BUDGETS = (2, 4, 8, 16)
DEFAULT_STRATEGIES = ("parallel", "iterative", "fixed_hybrid", "adaptive_hybrid")
UNDERLYING_STRATEGY = {
    "parallel": "parallel_sampling",
    "iterative": "iterative_refinement",
    "fixed_hybrid": "hybrid_breadth_depth",
    "adaptive_hybrid": "hybrid_breadth_depth",
}


@dataclass(frozen=True)
class PromptCase:
    k: int | None
    prompt_idx: int
    prompt: str


@dataclass(frozen=True)
class AllocationPrediction:
    prompt_idx: int
    k: int | None
    prompt: str
    budget: int
    raw_completion: str | None
    allocation: str
    iter_steps: int
    parallel_branches: int
    budget_valid: bool
    fallback_used: bool


def slugify(text: str, max_len: int = 50) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip()).strip("_")
    return slug[:max_len] or "prompt"


def parse_k_counts(raw: str) -> dict[int, int]:
    out: dict[int, int] = {}
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        k_s, n_s = item.split(":", 1)
        out[int(k_s)] = int(n_s)
    return out


def load_prompts_from_conceptmix(k_counts: dict[int, int], seed: int, conceptmix_dir: Path) -> list[PromptCase]:
    all_prompts: list[PromptCase] = []
    for k, n in sorted(k_counts.items()):
        path = conceptmix_dir / f"300_sentences_k={k}.json"
        if not path.exists():
            raise SystemExit(
                f"Missing ConceptMix prompt file: {path}. "
                "Either provide --prompts-jsonl or set --conceptmix-dir to the directory "
                "containing 300_sentences_k={1..7}.json."
            )
        rows = json.loads(path.read_text(encoding="utf-8"))
        clean = []
        for r in rows:
            questions = [q.strip() for q in r.get("question", []) if q and q.strip()]
            if len(questions) >= k:
                clean.append(r)
        rng = random.Random(seed + k)
        rng.shuffle(clean)
        for fallback_idx, row in enumerate(clean[:n]):
            all_prompts.append(
                PromptCase(
                    k=k,
                    prompt_idx=int(row.get("index", fallback_idx)),
                    prompt=str(row["sentence"]),
                )
            )
    random.Random(seed).shuffle(all_prompts)
    return all_prompts


def load_prompt_cases(args: argparse.Namespace) -> list[PromptCase]:
    cases: list[PromptCase] = []
    if args.prompt:
        cases.append(PromptCase(k=None, prompt_idx=0, prompt=args.prompt.strip()))
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8").strip()
        cases.append(PromptCase(k=None, prompt_idx=len(cases), prompt=prompt))
    if args.prompts_jsonl:
        with Path(args.prompts_jsonl).open("r", encoding="utf-8") as f:
            for line_idx, line in enumerate(f):
                if not line.strip():
                    continue
                row = json.loads(line)
                cases.append(
                    PromptCase(
                        k=row.get("k") or row.get("k_concepts"),
                        prompt_idx=int(row.get("index", row.get("prompt_idx", line_idx))),
                        prompt=str(row.get("sentence") or row["prompt"]),
                    )
                )
    if args.k_counts:
        cases.extend(load_prompts_from_conceptmix(parse_k_counts(args.k_counts), args.seed, Path(args.conceptmix_dir)))
    if not cases:
        raise SystemExit("Provide --prompt, --prompt-file, --prompts-jsonl, or --k-counts.")
    return cases


def valid_allocations_for_budget(budget: int) -> list[tuple[int, int]]:
    return [(n, budget // n) for n in range(1, budget + 1) if budget % n == 0]


def fixed_hybrid_allocation(budget: int) -> tuple[int, int]:
    if budget <= 1:
        return (1, 1)
    if budget % 2 == 0:
        return (budget // 2, 2)
    return (budget, 1)


def fallback_allocation(budget: int, fallback: str) -> tuple[int, int]:
    if fallback == "parallel":
        return (1, budget)
    if fallback == "iterative":
        return (budget, 1)
    if fallback == "fixed":
        return fixed_hybrid_allocation(budget)
    raise ValueError(f"Unknown fallback allocation policy: {fallback}")


def parse_allocation_text(text: str) -> tuple[int, int] | None:
    match = re.search(r"\b(\d+)i_(\d+)p\b", text)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


class AdaptiveAllocator:
    def __init__(
        self,
        *,
        base: str,
        adapter: str,
        max_seq_length: int,
        max_new_tokens: int,
        do_sample: bool,
        temperature: float,
        top_p: float,
        seed: int,
    ) -> None:
        sys.path.insert(0, str(REPO_ROOT / "allocation_trainer" / "src"))
        from common import build_chat  # type: ignore
        from unsloth import FastLanguageModel  # type: ignore
        from peft import PeftModel  # type: ignore
        import torch  # type: ignore

        self._build_chat = build_chat
        self._torch = torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
        print(f"[adaptive] loading base={base} adapter={adapter}", flush=True)
        self.model, self.tokenizer = FastLanguageModel.from_pretrained(
            model_name=base,
            max_seq_length=max_seq_length,
            load_in_4bit=False,
            load_in_16bit=True,
            fast_inference=False,
        )
        self.model = PeftModel.from_pretrained(self.model, adapter, is_trainable=False)
        FastLanguageModel.for_inference(self.model)
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.text_tokenizer = getattr(self.tokenizer, "tokenizer", self.tokenizer)
        self.text_tokenizer.padding_side = "left"
        self.max_new_tokens = max_new_tokens
        self.do_sample = do_sample
        self.temperature = temperature
        self.top_p = top_p

    def predict(self, prompt: str, budget: int) -> tuple[str, tuple[int, int] | None]:
        msgs = self._build_chat(prompt, budget, assistant_completion=None)
        rendered = self.tokenizer.apply_chat_template(
            msgs,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        enc = self.text_tokenizer(rendered, return_tensors="pt").to(self.model.device)
        out = self.model.generate(
            **enc,
            max_new_tokens=self.max_new_tokens,
            do_sample=self.do_sample,
            temperature=self.temperature if self.do_sample else 1.0,
            top_p=self.top_p if self.do_sample else 1.0,
            pad_token_id=self.text_tokenizer.pad_token_id,
            eos_token_id=self.text_tokenizer.eos_token_id,
        )
        gen = self.text_tokenizer.decode(out[0][enc["input_ids"].size(1) :], skip_special_tokens=True).strip()
        return gen, parse_allocation_text(gen)

    def predict_batch(self, items: list[tuple[str, int]]) -> list[tuple[str, tuple[int, int] | None]]:
        rendered_prompts = []
        for prompt, budget in items:
            msgs = self._build_chat(prompt, budget, assistant_completion=None)
            rendered_prompts.append(
                self.tokenizer.apply_chat_template(
                    msgs,
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=False,
                )
            )
        enc = self.text_tokenizer(rendered_prompts, return_tensors="pt", padding=True).to(self.model.device)
        out = self.model.generate(
            **enc,
            max_new_tokens=self.max_new_tokens,
            do_sample=self.do_sample,
            temperature=self.temperature if self.do_sample else 1.0,
            top_p=self.top_p if self.do_sample else 1.0,
            pad_token_id=self.text_tokenizer.pad_token_id,
            eos_token_id=self.text_tokenizer.eos_token_id,
        )
        prompt_width = enc["input_ids"].size(1)
        results = []
        for row in out:
            gen = self.text_tokenizer.decode(row[prompt_width:], skip_special_tokens=True).strip()
            results.append((gen, parse_allocation_text(gen)))
        return results

    def close(self) -> None:
        del self.model
        del self.tokenizer
        if self._torch.cuda.is_available():
            self._torch.cuda.empty_cache()
        gc.collect()


def prediction_key(case: PromptCase, budget: int) -> str:
    return f"{case.k}:{case.prompt_idx}:{budget}:{case.prompt}"


def load_predictions(path: Path) -> dict[str, AllocationPrediction]:
    predictions: dict[str, AllocationPrediction] = {}
    if not path.exists():
        return predictions
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            case = PromptCase(k=row.get("k"), prompt_idx=int(row["prompt_idx"]), prompt=row["prompt"])
            predictions[prediction_key(case, int(row["budget"]))] = AllocationPrediction(
                prompt_idx=int(row["prompt_idx"]),
                k=row.get("k"),
                prompt=row["prompt"],
                budget=int(row["budget"]),
                raw_completion=row.get("raw_completion"),
                allocation=row["allocation"],
                iter_steps=int(row["iter_steps"]),
                parallel_branches=int(row["parallel_branches"]),
                budget_valid=bool(row["budget_valid"]),
                fallback_used=bool(row.get("fallback_used", False)),
            )
    return predictions


def write_prediction(path: Path, pred: AllocationPrediction) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(pred.__dict__, ensure_ascii=False) + "\n")


def precompute_adaptive_predictions(
    *,
    cases: list[PromptCase],
    budgets: list[int],
    predictions_path: Path,
    args: argparse.Namespace,
) -> dict[str, AllocationPrediction]:
    predictions = load_predictions(predictions_path)
    missing = [(case, budget) for case in cases for budget in budgets if prediction_key(case, budget) not in predictions]
    if not missing:
        print(f"[adaptive] predictions already complete: {predictions_path}", flush=True)
        return predictions
    if args.no_predict_adaptive:
        raise SystemExit(f"Missing adaptive predictions in {predictions_path}; rerun without --no-predict-adaptive.")
    if not args.allocation_adapter:
        raise SystemExit(
            "adaptive_hybrid needs --allocation-adapter pointing to a trained LoRA adapter "
            "(for example allocation_trainer/runs/sft_only/best_lora)."
        )

    allocator = AdaptiveAllocator(
        base=args.allocation_base,
        adapter=args.allocation_adapter,
        max_seq_length=args.allocation_max_seq_length,
        max_new_tokens=args.allocation_max_new_tokens,
        do_sample=args.allocation_sample,
        temperature=args.allocation_temperature,
        top_p=args.allocation_top_p,
        seed=args.allocation_seed if args.allocation_seed is not None else args.seed,
    )
    try:
        for start in range(0, len(missing), args.allocation_batch_size):
            batch = missing[start : start + args.allocation_batch_size]
            batch_outputs = allocator.predict_batch([(case.prompt, budget) for case, budget in batch])
            for offset, ((case, budget), (raw, parsed)) in enumerate(zip(batch, batch_outputs), start=1):
                idx = start + offset
                fallback_used = False
                if parsed is None or parsed[0] * parsed[1] != budget or parsed[0] < 1 or parsed[1] < 1:
                    parsed = fallback_allocation(budget, args.invalid_adaptive_fallback)
                    fallback_used = True
                n, m = parsed
                pred = AllocationPrediction(
                    prompt_idx=case.prompt_idx,
                    k=case.k,
                    prompt=case.prompt,
                    budget=budget,
                    raw_completion=raw,
                    allocation=f"{n}i_{m}p",
                    iter_steps=n,
                    parallel_branches=m,
                    budget_valid=(n * m == budget and n >= 1 and m >= 1),
                    fallback_used=fallback_used,
                )
                predictions[prediction_key(case, budget)] = pred
                write_prediction(predictions_path, pred)
                print(
                    f"[adaptive] {idx}/{len(missing)} k={case.k} idx={case.prompt_idx} "
                    f"B={budget} raw={raw!r} alloc={pred.allocation} fallback={fallback_used}",
                    flush=True,
                )
    finally:
        allocator.close()
    return predictions


def run_prompt_strategy(
    *,
    case: PromptCase,
    budget: int,
    strategy_label: str,
    run_name: str,
    extra_args: list[str],
    args: argparse.Namespace,
) -> int:
    cmd = [
        sys.executable,
        str(RUNNER),
        "--prompt",
        case.prompt,
        "--run-name",
        run_name,
        "--output-root",
        args.output_root,
        "--strategies",
        UNDERLYING_STRATEGY[strategy_label],
        "--wait-for-servers",
        "--wait-timeout-sec",
        str(args.wait_timeout_sec),
        "--size",
        args.size,
        "--seed",
        str(args.seed),
        "--true-cfg-scale",
        str(args.true_cfg_scale),
        "--generation-steps",
        str(args.generation_steps),
        "--edit-steps",
        str(args.edit_steps),
        "--timeout",
        str(args.timeout),
        "--t2i-base-url",
        args.t2i_base_url,
        "--i2i-base-url",
        args.i2i_base_url,
        "--llm-base-url",
        args.llm_base_url,
        "--question-base-url",
        args.llm_base_url,
        "--planner-base-url",
        args.llm_base_url,
        "--tt-verifier-base-url",
        args.llm_base_url,
        "--feedback-base-url",
        args.llm_base_url,
        "--final-verifier-base-url",
        args.llm_base_url,
    ] + extra_args
    if args.no_early_stop:
        cmd.append("--no-early-stop")
    if args.quiet_children:
        cmd.append("--quiet")
    print(f"  CMD: {' '.join(cmd[:10])} ...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=args.child_timeout)
    run_dir = Path(args.output_root) / run_name
    (run_dir / "sweep_stdout.txt").write_text(result.stdout, encoding="utf-8")
    (run_dir / "sweep_stderr.txt").write_text(result.stderr, encoding="utf-8")
    if result.returncode != 0:
        print(f"  FAILED rc={result.returncode}: {result.stderr[-800:]}", flush=True)
    else:
        print(f"  done {strategy_label} B={budget}", flush=True)
    return result.returncode


def strategy_args(
    strategy_label: str,
    budget: int,
    pred: AllocationPrediction | None,
) -> list[str]:
    if strategy_label == "parallel":
        return ["--num-parallel", str(budget)]
    if strategy_label == "iterative":
        return ["--max-iterative-steps", str(budget)]
    if strategy_label == "fixed_hybrid":
        n, m = fixed_hybrid_allocation(budget)
        return ["--hybrid-parallel", str(m), "--hybrid-refine-steps", str(max(0, n - 1))]
    if strategy_label == "adaptive_hybrid":
        if pred is None:
            raise ValueError("adaptive_hybrid requires a precomputed allocation prediction")
        return [
            "--hybrid-parallel",
            str(pred.parallel_branches),
            "--hybrid-refine-steps",
            str(max(0, pred.iter_steps - 1)),
        ]
    raise ValueError(f"Unknown strategy label: {strategy_label}")


def run_dir_has_summary(output_root: Path, run_name: str, strategy_label: str) -> bool:
    strategy = UNDERLYING_STRATEGY[strategy_label]
    return (output_root / run_name / "strategies" / strategy / "strategy_summary.json").exists()


def write_manifest(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def aggregate_results(output_root: Path, prefix: str, out_dir: Path) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for manifest_path in sorted(output_root.glob(f"{prefix}_*/sweep_manifest.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        strategy_label = manifest["strategy_label"]
        strategy_dir = manifest_path.parent / "strategies" / UNDERLYING_STRATEGY[strategy_label]
        summary_path = strategy_dir / "strategy_summary.json"
        score = None
        if summary_path.exists():
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            score = summary.get("final_score")
        rows.append(
            {
                **manifest,
                "run_dir": str(manifest_path.parent),
                "has_summary": summary_path.exists(),
                "final_score": score,
                "full_solve": (float(score) == 1.0) if isinstance(score, (int, float)) else None,
            }
        )

    stats: dict[str, dict[str, Any]] = {}
    groups: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault((row["strategy_label"], int(row["budget"])), []).append(row)
    for (strategy_label, budget), group in sorted(groups.items()):
        scores = [float(r["final_score"]) for r in group if isinstance(r.get("final_score"), (int, float))]
        solves = [r["full_solve"] for r in group if isinstance(r.get("full_solve"), bool)]
        stats[f"{strategy_label}_B{budget}"] = {
            "n": len(scores),
            "mean_score": sum(scores) / len(scores) if scores else None,
            "full_solve_rate_pct": 100.0 * sum(bool(x) for x in solves) / len(solves) if solves else None,
        }

    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"{prefix}_aggregate_{stamp}.json"
    out_csv = out_dir / f"{prefix}_rows_{stamp}.csv"
    out_json.write_text(json.dumps({"rows": rows, "stats": stats}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if rows:
        fieldnames = sorted({k for r in rows for k in r.keys()})
        with out_csv.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
    print(json.dumps({"aggregate_json": str(out_json), "aggregate_csv": str(out_csv), "stats": stats}, indent=2), flush=True)
    return {"rows": rows, "stats": stats, "aggregate_json": str(out_json), "aggregate_csv": str(out_csv)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Qwen-Image budget sweep for parallel/iterative/fixed/adaptive hybrid.")
    parser.add_argument("--prompt")
    parser.add_argument("--prompt-file")
    parser.add_argument("--prompts-jsonl")
    parser.add_argument("--k-counts", help="ConceptMix sampling counts like '1:5,2:5,3:10'.")
    parser.add_argument(
        "--conceptmix-dir",
        default=str(DEFAULT_CONCEPTMIX_DIR),
        help="Directory containing ConceptMix prompt files named 300_sentences_k={1..7}.json.",
    )
    parser.add_argument("--budgets", default=",".join(str(b) for b in DEFAULT_BUDGETS))
    parser.add_argument("--strategies", default=",".join(DEFAULT_STRATEGIES))
    parser.add_argument("--prefix", default="budget_sweep_qwen")
    parser.add_argument("--output-root", default=str(REPO_ROOT / "tt_eval_main" / "tt_eval_runs_budget_sweep"))
    parser.add_argument("--aggregate-dir", default=str(REPO_ROOT / "tt_eval_main" / "tt_eval_runs_budget_sweep" / "_aggregates"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--size", default="1024x1024")
    parser.add_argument("--generation-steps", type=int, default=50)
    parser.add_argument("--edit-steps", type=int, default=50)
    parser.add_argument("--true-cfg-scale", type=float, default=5.0)
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--child-timeout", type=int, default=7200)
    parser.add_argument("--wait-timeout-sec", type=int, default=180)
    parser.add_argument("--t2i-base-url", default="http://127.0.0.1:5018")
    parser.add_argument("--i2i-base-url", default="http://127.0.0.1:5019")
    parser.add_argument("--llm-base-url", default="http://127.0.0.1:8010/v1")
    parser.add_argument("--allocation-base", default="unsloth/Qwen3.5-2B")
    parser.add_argument(
        "--allocation-adapter",
        default=None,
        help="Path to the trained allocation-router LoRA adapter. Required for adaptive_hybrid unless using the base model.",
    )
    parser.add_argument("--allocation-max-seq-length", type=int, default=768)
    parser.add_argument("--allocation-max-new-tokens", type=int, default=16)
    parser.add_argument("--allocation-sample", action="store_true", help="Sample allocation completions instead of greedy decode.")
    parser.add_argument("--allocation-temperature", type=float, default=0.7)
    parser.add_argument("--allocation-top-p", type=float, default=0.9)
    parser.add_argument("--allocation-seed", type=int, default=None, help="Optional RNG seed for sampled allocation decoding.")
    parser.add_argument("--allocation-batch-size", type=int, default=32, help="Batch size for adaptive allocation prediction.")
    parser.add_argument("--predictions-file", default=None)
    parser.add_argument("--invalid-adaptive-fallback", choices=("fixed", "parallel", "iterative"), default="fixed")
    parser.add_argument("--no-predict-adaptive", action="store_true")
    parser.add_argument("--predict-only", action="store_true")
    parser.add_argument("--no-early-stop", action="store_true", help="Spend the configured visual-step budget.")
    parser.add_argument("--quiet-children", action="store_true")
    parser.add_argument("--restart", action="store_true", help="Run even if the strategy summary already exists.")
    parser.add_argument("--aggregate-only", action="store_true")
    args = parser.parse_args()

    budgets = [int(x) for x in args.budgets.split(",") if x.strip()]
    strategies = [s.strip() for s in args.strategies.split(",") if s.strip()]
    unknown = [s for s in strategies if s not in DEFAULT_STRATEGIES]
    if unknown:
        raise SystemExit(f"Unknown strategy labels: {unknown}. Choices: {DEFAULT_STRATEGIES}")

    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    if args.aggregate_only:
        aggregate_results(output_root, args.prefix, Path(args.aggregate_dir))
        return

    cases = load_prompt_cases(args)
    predictions_path = Path(args.predictions_file) if args.predictions_file else output_root / f"{args.prefix}_adaptive_allocations.jsonl"
    predictions: dict[str, AllocationPrediction] = {}
    if "adaptive_hybrid" in strategies:
        predictions = precompute_adaptive_predictions(
            cases=cases,
            budgets=budgets,
            predictions_path=predictions_path,
            args=args,
        )
    if args.predict_only:
        print(f"[done] wrote adaptive predictions to {predictions_path}", flush=True)
        return

    print(
        f"[sweep] prompts={len(cases)} budgets={budgets} strategies={strategies} output_root={output_root}",
        flush=True,
    )
    successes = 0
    failures = 0
    skipped = 0
    started = time.time()
    for case_idx, case in enumerate(cases, start=1):
        for budget in budgets:
            pred = predictions.get(prediction_key(case, budget))
            for strategy_label in strategies:
                ts = time.strftime("%Y%m%d_%H%M%S")
                k_tag = f"k{case.k}" if case.k is not None else "kNA"
                run_name = (
                    f"{args.prefix}_{strategy_label}_B{budget}_{k_tag}_i{case.prompt_idx}_"
                    f"{ts}_{slugify(case.prompt, 30)}"
                )
                if not args.restart:
                    existing = sorted(output_root.glob(f"{args.prefix}_{strategy_label}_B{budget}_{k_tag}_i{case.prompt_idx}_*"))
                    existing = [p for p in existing if run_dir_has_summary(output_root, p.name, strategy_label)]
                    if existing:
                        skipped += 1
                        continue
                print(
                    f"\n[{case_idx}/{len(cases)}] strategy={strategy_label} B={budget} "
                    f"k={case.k} idx={case.prompt_idx} prompt={case.prompt[:80]!r}",
                    flush=True,
                )
                extra_args = strategy_args(strategy_label, budget, pred)
                run_dir = output_root / run_name
                write_manifest(
                    run_dir / "sweep_manifest.json",
                    {
                        "prefix": args.prefix,
                        "strategy_label": strategy_label,
                        "underlying_strategy": UNDERLYING_STRATEGY[strategy_label],
                        "budget": budget,
                        "k": case.k,
                        "prompt_idx": case.prompt_idx,
                        "prompt": case.prompt,
                        "adaptive_prediction": pred.__dict__ if pred else None,
                        "strategy_args": extra_args,
                        "budget_convention": (
                            "parallel: B independent T2I generations; iterative: B visual steps in one stream; "
                            "hybrid: M parallel streams x N visual steps, where N*M=B and refine_steps=N-1"
                        ),
                    },
                )
                rc = run_prompt_strategy(
                    case=case,
                    budget=budget,
                    strategy_label=strategy_label,
                    run_name=run_name,
                    extra_args=extra_args,
                    args=args,
                )
                if rc == 0:
                    successes += 1
                else:
                    failures += 1

    elapsed = (time.time() - started) / 60.0
    print(f"\n[sweep] done in {elapsed:.1f} min successes={successes} failures={failures} skipped={skipped}")
    aggregate_results(output_root, args.prefix, Path(args.aggregate_dir))


if __name__ == "__main__":
    main()
