from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .components import FeedbackProvider, Planner, QuestionVerifier
from .image_backends import ImageBackend
from .json_utils import append_jsonl, link_or_copy_file, write_json


@dataclass
class StrategyConfig:
    size: str = "1024x1024"
    generation_steps: int = 50
    sampler_depth_steps: int = 100
    edit_steps: int = 50
    true_cfg_scale: float = 5.0
    seed: int = 42
    num_parallel: int = 4
    parallel_workers: int = 1
    max_plan_steps: int = 8
    max_iterative_steps: int = 8
    hybrid_parallel: int = 4
    hybrid_top_k: int = 1
    hybrid_refine_steps: int = 4
    stop_score: float = 1.0
    early_stop: bool = True
    verbose: bool = True


@dataclass
class StrategyContext:
    prompt: str
    questions: list[str]
    image_backend: ImageBackend
    tt_verifier: QuestionVerifier
    feedback_provider: FeedbackProvider
    planner: Planner
    final_verifier: QuestionVerifier
    config: StrategyConfig


def run_sampler_depth(context: StrategyContext, output_dir: Path) -> dict[str, Any]:
    strategy_dir = output_dir / "sampler_depth"
    images_dir = strategy_dir / "images"
    json_dir = strategy_dir / "json"
    # Generate at multiple step counts (milestones) to show progression.
    # Same seed throughout so images show the same composition at increasing
    # quality. Only the final (highest step count) is scored.
    total_steps = context.config.sampler_depth_steps
    base_steps = context.config.generation_steps
    # Milestones: evenly spaced from base_steps to total_steps inclusive.
    n_milestones = max(2, min(6, total_steps // base_steps))
    if total_steps <= base_steps:
        milestones = [total_steps]
    else:
        step_size = (total_steps - base_steps) // (n_milestones - 1)
        milestones = [base_steps + i * step_size for i in range(n_milestones - 1)] + [total_steps]
    # Deduplicate and sort.
    milestones = sorted(set(milestones))
    milestone_records: list[dict[str, Any]] = []
    final_image_path = None
    for steps in milestones:
        image_path = images_dir / f"steps_{steps:03d}.png"
        _log(context, f"[sampler_depth] generating {image_path} with {steps} steps")
        context.image_backend.generate(
            prompt=context.prompt,
            output_path=image_path,
            size=context.config.size,
            steps=steps,
            true_cfg_scale=context.config.true_cfg_scale,
            seed=context.config.seed,
        )
        milestone_records.append({"steps": steps, "image_path": str(image_path)})
        final_image_path = image_path
    # Score only the final (highest step count) image.
    _log(context, f"[sampler_depth] verifier on {final_image_path}")
    verification = _tt_eval(context, final_image_path, json_dir / "verification.json")
    link_or_copy_file(final_image_path, strategy_dir / "final.png")
    _log(context, f"[sampler_depth] score={verification['mean_score']:.3f}")
    return _write_strategy_summary(
        strategy_dir,
        {
            "strategy": "sampler_depth",
            "description": "Single generation with increased denoising steps. Intermediate step-count images saved for visualization.",
            "final_image": str(final_image_path),
            "final_score": verification["mean_score"],
            "sampler_depth_steps": total_steps,
            "milestones": milestone_records,
            "artifacts": {"images": [r["image_path"] for r in milestone_records]},
        },
    )


def run_parallel_sampling(context: StrategyContext, output_dir: Path) -> dict[str, Any]:
    strategy_dir = output_dir / "parallel_sampling"
    images_dir = strategy_dir / "images"
    json_dir = strategy_dir / "json"
    images_dir.mkdir(parents=True, exist_ok=True)
    candidates = _generate_parallel_candidates(
        context=context,
        prompt=context.prompt,
        count=context.config.num_parallel,
        images_dir=images_dir,
        prefix="candidate",
        steps=context.config.generation_steps,
        seed_offset=1000,
    )
    candidate_records = []
    for index, image_path in enumerate(candidates):
        _log(context, f"[parallel_sampling] test-time verifier on candidate {index}: {image_path}")
        verification = _tt_eval(context, image_path, json_dir / f"candidate_{index:02d}_tt_verification.json")
        record = {
            "index": index,
            "image_path": str(image_path),
            "test_time_verification": verification,
            "test_time_score": verification["mean_score"],
        }
        candidate_records.append(record)
        append_jsonl(strategy_dir / "events.jsonl", {"event": "candidate_verified", **record})
        _log(context, f"[parallel_sampling] candidate {index} score={verification['mean_score']:.3f}")
    best = _best_record(candidate_records, "test_time_score")
    final_image = Path(best["image_path"])
    _log(context, f"[parallel_sampling] selected candidate {best['index']}: {final_image}")
    link_or_copy_file(final_image, strategy_dir / "best.png")
    link_or_copy_file(final_image, strategy_dir / "final.png")
    _log(context, f"[parallel_sampling] final_score={best['test_time_score']:.3f}")
    return _write_strategy_summary(
        strategy_dir,
        {
            "strategy": "parallel_sampling",
            "description": "Multiple independent seed generations followed by in-loop verifier selection.",
            "num_candidates": len(candidate_records),
            "best_candidate_index": best["index"],
            "final_image": str(final_image),
            "final_score": best["test_time_score"],
            "candidate_records": candidate_records,
        },
    )


def run_step_by_step(context: StrategyContext, output_dir: Path) -> dict[str, Any]:
    strategy_dir = output_dir / "step_by_step"
    images_dir = strategy_dir / "images"
    json_dir = strategy_dir / "json"
    _log(context, f"[step_by_step] requesting plan with max_steps={context.config.max_plan_steps}")
    plan = context.planner.plan(context.prompt, context.config.max_plan_steps)
    write_json(json_dir / "plan.json", plan)
    append_jsonl(strategy_dir / "events.jsonl", {"event": "plan", "plan": plan})
    step_prompts = plan["steps"]
    _log(context, f"[step_by_step] planner returned {len(step_prompts)} steps")
    current_image: Path | None = None
    step_records = []
    for index, step_prompt in enumerate(step_prompts):
        if index == 0:
            image_path = images_dir / f"step_{index:02d}_generate.png"
            _log(context, f"[step_by_step] step {index}: generate {image_path}")
            context.image_backend.generate(
                prompt=_first_step_prompt(context.prompt, step_prompt),
                output_path=image_path,
                size=context.config.size,
                steps=context.config.generation_steps,
                true_cfg_scale=context.config.true_cfg_scale,
                seed=context.config.seed,
            )
        else:
            assert current_image is not None
            image_path = images_dir / f"step_{index:02d}_edit.png"
            _log(context, f"[step_by_step] step {index}: edit {current_image} -> {image_path}")
            context.image_backend.edit(
                prompt=_step_edit_prompt(context.prompt, step_prompt),
                input_image_path=current_image,
                output_path=image_path,
                size=context.config.size,
                steps=context.config.edit_steps,
                true_cfg_scale=context.config.true_cfg_scale,
                seed=context.config.seed + index,
            )
        current_image = image_path
        _log(context, f"[step_by_step] step {index}: test-time verifier")
        verification = _tt_eval(context, image_path, json_dir / f"step_{index:02d}_tt_verification.json")
        record = {
            "step": index,
            "prompt": step_prompt,
            "image_path": str(image_path),
            "test_time_verification": verification,
            "test_time_score": verification["mean_score"],
        }
        step_records.append(record)
        append_jsonl(strategy_dir / "events.jsonl", {"event": "step_complete", **record})
        _log(context, f"[step_by_step] step {index}: score={verification['mean_score']:.3f}")
    if current_image is None:
        raise RuntimeError("Step-by-step strategy did not produce an image.")
    # Select best image across all construction steps using in-loop verifier.
    best_step = max(step_records, key=lambda r: r.get("test_time_score", 0.0))
    best_image = Path(best_step["image_path"])
    best_score = best_step["test_time_score"]
    link_or_copy_file(best_image, strategy_dir / "final.png")
    _log(context, f"[step_by_step] best_score={best_score:.3f} (step={best_step['step']})")
    return _write_strategy_summary(
        strategy_dir,
        {
            "strategy": "step_by_step",
            "description": "Planner decomposes prompt and image editor constructs the scene progressively. Best step selected by in-loop verifier.",
            "plan": plan,
            "steps": step_records,
            "final_image": str(best_image),
            "final_score": best_score,
            "best_step_index": best_step["step"],
        },
    )


def run_iterative_refinement(context: StrategyContext, output_dir: Path) -> dict[str, Any]:
    strategy_dir = output_dir / "iterative_refinement"
    images_dir = strategy_dir / "images"
    json_dir = strategy_dir / "json"
    current_image = images_dir / "step_00_generate.png"
    prompt_history = [context.prompt]
    _log(context, f"[iterative_refinement] initial generate {current_image}")
    context.image_backend.generate(
        prompt=context.prompt,
        output_path=current_image,
        size=context.config.size,
        steps=context.config.generation_steps,
        true_cfg_scale=context.config.true_cfg_scale,
        seed=context.config.seed,
    )
    step_records = []
    for step_index in range(context.config.max_iterative_steps):
        _log(context, f"[iterative_refinement] step {step_index}: test-time verifier on {current_image}")
        verification = _tt_eval(context, current_image, json_dir / f"step_{step_index:02d}_tt_verification.json")
        record: dict[str, Any] = {
            "step": step_index,
            "image_path": str(current_image),
            "prompt": prompt_history[-1],
            "test_time_verification": verification,
            "test_time_score": verification["mean_score"],
        }
        if _should_stop(verification, context.config) or step_index == context.config.max_iterative_steps - 1:
            record["feedback"] = {"action": "STOP", "edit_prompt": ""}
            step_records.append(record)
            append_jsonl(strategy_dir / "events.jsonl", {"event": "iteration_stop", **record})
            _log(context, f"[iterative_refinement] step {step_index}: stop score={verification['mean_score']:.3f}")
            break
        _log(context, f"[iterative_refinement] step {step_index}: requesting feedback")
        feedback = context.feedback_provider.propose(
            image_path=current_image,
            prompt=context.prompt,
            verification=verification,
            prompt_history=prompt_history,
            step_index=step_index,
            max_steps=context.config.max_iterative_steps,
        )
        if feedback["action"] == "STOP" and not context.config.early_stop:
            feedback["action"] = "CONTINUE"
            feedback["edit_prompt"] = _budget_continuation_prompt(context.prompt, verification)
        write_json(json_dir / f"step_{step_index:02d}_feedback.json", feedback)
        record["feedback"] = feedback
        step_records.append(record)
        append_jsonl(strategy_dir / "events.jsonl", {"event": "iteration_feedback", **record})
        _log(
            context,
            f"[iterative_refinement] step {step_index}: feedback action={feedback['action']} score={verification['mean_score']:.3f}",
        )
        if feedback["action"] == "STOP":
            break
        edit_prompt = feedback["edit_prompt"]
        prompt_history.append(edit_prompt)
        next_image = images_dir / f"step_{step_index + 1:02d}_edit.png"
        _log(context, f"[iterative_refinement] step {step_index}: edit {current_image} -> {next_image}")
        context.image_backend.edit(
            prompt=edit_prompt,
            input_image_path=current_image,
            output_path=next_image,
            size=context.config.size,
            steps=context.config.edit_steps,
            true_cfg_scale=context.config.true_cfg_scale,
            seed=context.config.seed + step_index + 1,
        )
        current_image = next_image
    _log(context, f"[iterative_refinement] selecting best image across trajectory")
    # Select best image across all steps using the in-loop test-time verifier
    # scores (no separate "final verifier" — ultimate eval is done externally).
    best_step = max(step_records, key=lambda r: r.get("test_time_score", 0.0))
    best_image = Path(best_step["image_path"])
    best_score = best_step["test_time_score"]
    link_or_copy_file(best_image, strategy_dir / "final.png")
    _log(context, f"[iterative_refinement] best_score={best_score:.3f} (step={best_step['step']})")
    return _write_strategy_summary(
        strategy_dir,
        {
            "strategy": "iterative_refinement",
            "description": "Generate full image, verify, propose targeted edit, and repeat. Best image across trajectory selected by in-loop verifier.",
            "steps": step_records,
            "final_image": str(best_image),
            "final_score": best_score,
            "best_step_index": best_step["step"],
            "last_image": str(current_image),
        },
    )


def run_hybrid_breadth_depth(context: StrategyContext, output_dir: Path) -> dict[str, Any]:
    """Hybrid: K independent parallel streams, each running full iterative
    refinement. At the end, pick the stream with the highest final verifier
    score. Ties broken randomly (first encountered wins).

    Budget = hybrid_parallel * (1 initial T2I + hybrid_refine_steps edits).
    """
    strategy_dir = output_dir / "hybrid_breadth_depth"
    json_dir = strategy_dir / "json"
    num_streams = context.config.hybrid_parallel
    refine_steps = context.config.hybrid_refine_steps
    _log(
        context,
        f"[hybrid_breadth_depth] {num_streams} independent streams, each with up to {refine_steps} refinement steps",
    )
    branches: list[dict[str, Any]] = []
    for stream_idx in range(num_streams):
        branch = _run_independent_stream(
            context=context,
            strategy_dir=strategy_dir,
            stream_idx=stream_idx,
            refine_steps=refine_steps,
        )
        branches.append(branch)
    best_branch = _best_record(branches, "final_score")
    final_image = Path(best_branch["final_image"])
    link_or_copy_file(final_image, strategy_dir / "final.png")
    _log(
        context,
        f"[hybrid_breadth_depth] selected stream {best_branch['stream_idx']} final_score={best_branch['final_score']:.3f}",
    )
    return _write_strategy_summary(
        strategy_dir,
        {
            "strategy": "hybrid_breadth_depth",
            "description": "K independent parallel streams each running iterative refinement; best image across all steps across all streams selected by in-loop verifier.",
            "num_streams": num_streams,
            "refine_steps_per_stream": refine_steps,
            "branches": branches,
            "best_stream_idx": best_branch["stream_idx"],
            "final_image": str(final_image),
            "final_score": best_branch["final_score"],
        },
    )


def _run_independent_stream(
    *,
    context: StrategyContext,
    strategy_dir: Path,
    stream_idx: int,
    refine_steps: int,
) -> dict[str, Any]:
    """One independent stream: generate initial T2I, then iteratively refine."""
    branch_dir = strategy_dir / "streams" / f"stream_{stream_idx:02d}"
    images_dir = branch_dir / "images"
    json_dir = branch_dir / "json"
    images_dir.mkdir(parents=True, exist_ok=True)
    seed_base = context.config.seed + 2000 + stream_idx * 100
    # Initial T2I generation for this stream.
    current_image = images_dir / "step_00_generate.png"
    _log(context, f"[hybrid_breadth_depth] stream {stream_idx}: initial generate")
    context.image_backend.generate(
        prompt=context.prompt,
        output_path=current_image,
        size=context.config.size,
        steps=context.config.generation_steps,
        true_cfg_scale=context.config.true_cfg_scale,
        seed=seed_base,
    )
    prompt_history = [context.prompt]
    step_records: list[dict[str, Any]] = []
    for depth_index in range(refine_steps + 1):
        _log(
            context,
            f"[hybrid_breadth_depth] stream {stream_idx} step {depth_index}: test-time verifier",
        )
        verification = _tt_eval(context, current_image, json_dir / f"step_{depth_index:02d}_tt_verification.json")
        record: dict[str, Any] = {
            "step": depth_index,
            "image_path": str(current_image),
            "prompt": prompt_history[-1],
            "test_time_verification": verification,
            "test_time_score": verification["mean_score"],
        }
        if _should_stop(verification, context.config) or depth_index == refine_steps:
            record["feedback"] = {"action": "STOP", "edit_prompt": ""}
            step_records.append(record)
            append_jsonl(branch_dir / "events.jsonl", {"event": "stream_stop", **record})
            _log(
                context,
                f"[hybrid_breadth_depth] stream {stream_idx} step {depth_index}: stop score={verification['mean_score']:.3f}",
            )
            break
        _log(context, f"[hybrid_breadth_depth] stream {stream_idx} step {depth_index}: requesting feedback")
        feedback = context.feedback_provider.propose(
            image_path=current_image,
            prompt=context.prompt,
            verification=verification,
            prompt_history=prompt_history,
            step_index=depth_index,
            max_steps=refine_steps,
        )
        if feedback["action"] == "STOP" and not context.config.early_stop:
            feedback["action"] = "CONTINUE"
            feedback["edit_prompt"] = _budget_continuation_prompt(context.prompt, verification)
        write_json(json_dir / f"step_{depth_index:02d}_feedback.json", feedback)
        record["feedback"] = feedback
        step_records.append(record)
        append_jsonl(branch_dir / "events.jsonl", {"event": "stream_feedback", **record})
        _log(
            context,
            f"[hybrid_breadth_depth] stream {stream_idx} step {depth_index}: feedback action={feedback['action']} score={verification['mean_score']:.3f}",
        )
        if feedback["action"] == "STOP":
            break
        prompt_history.append(feedback["edit_prompt"])
        next_image = images_dir / f"step_{depth_index + 1:02d}_edit.png"
        _log(
            context,
            f"[hybrid_breadth_depth] stream {stream_idx} step {depth_index}: edit -> {next_image}",
        )
        context.image_backend.edit(
            prompt=feedback["edit_prompt"],
            input_image_path=current_image,
            output_path=next_image,
            size=context.config.size,
            steps=context.config.edit_steps,
            true_cfg_scale=context.config.true_cfg_scale,
            seed=seed_base + depth_index + 1,
        )
        current_image = next_image
    _log(context, f"[hybrid_breadth_depth] stream {stream_idx}: selecting best step")
    # Use in-loop test-time verifier scores to pick the best image in this
    # stream. No separate "final verifier" call.
    best_step = max(step_records, key=lambda r: r.get("test_time_score", 0.0))
    best_image = Path(best_step["image_path"])
    best_score = best_step["test_time_score"]
    link_or_copy_file(best_image, branch_dir / "best.png")
    _log(context, f"[hybrid_breadth_depth] stream {stream_idx}: best_score={best_score:.3f} (step={best_step['step']})")
    summary = {
        "stream_idx": stream_idx,
        "steps": step_records,
        "final_image": str(best_image),
        "final_score": best_score,
        "best_step_index": best_step["step"],
        "last_image": str(current_image),
    }
    write_json(branch_dir / "stream_summary.json", summary)
    return summary


STRATEGY_REGISTRY = {
    "sampler_depth": run_sampler_depth,
    "parallel": run_parallel_sampling,
    "parallel_sampling": run_parallel_sampling,
    "step_by_step": run_step_by_step,
    "step-by-step": run_step_by_step,
    "iterative": run_iterative_refinement,
    "iterative_refinement": run_iterative_refinement,
    "hybrid": run_hybrid_breadth_depth,
    "hybrid_breadth_depth": run_hybrid_breadth_depth,
}


def run_strategy(name: str, context: StrategyContext, output_dir: Path) -> dict[str, Any]:
    key = name.lower().strip()
    if key not in STRATEGY_REGISTRY:
        raise ValueError(f"Unknown strategy '{name}'. Choices: {sorted(STRATEGY_REGISTRY)}")
    _log(context, f"[strategy] start {key}")
    return STRATEGY_REGISTRY[key](context, output_dir)


def _generate_parallel_candidates(
    *,
    context: StrategyContext,
    prompt: str,
    count: int,
    images_dir: Path,
    prefix: str,
    steps: int,
    seed_offset: int,
) -> list[Path]:
    images_dir.mkdir(parents=True, exist_ok=True)

    def generate_one(index: int) -> Path:
        image_path = images_dir / f"{prefix}_{index:02d}.png"
        _log(context, f"[parallel] generate {prefix} {index}: {image_path}")
        context.image_backend.generate(
            prompt=prompt,
            output_path=image_path,
            size=context.config.size,
            steps=steps,
            true_cfg_scale=context.config.true_cfg_scale,
            seed=context.config.seed + seed_offset + index,
        )
        return image_path

    if context.config.parallel_workers <= 1 or count <= 1:
        return [generate_one(index) for index in range(count)]
    image_paths: list[Path | None] = [None] * count
    with ThreadPoolExecutor(max_workers=context.config.parallel_workers) as executor:
        futures = {executor.submit(generate_one, index): index for index in range(count)}
        for future in as_completed(futures):
            image_paths[futures[future]] = future.result()
    return [path for path in image_paths if path is not None]


def _tt_eval(context: StrategyContext, image_path: Path, output_path: Path) -> dict[str, Any]:
    verification = context.tt_verifier.verify(image_path=image_path, prompt=context.prompt, questions=context.questions)
    write_json(output_path, verification)
    return verification


def _write_strategy_summary(strategy_dir: Path, summary: dict[str, Any]) -> dict[str, Any]:
    write_json(strategy_dir / "strategy_summary.json", summary)
    return summary


def _log(context: StrategyContext, message: str) -> None:
    if context.config.verbose:
        print(message, flush=True)


def _best_record(records: list[dict[str, Any]], score_key: str) -> dict[str, Any]:
    if not records:
        raise RuntimeError("No records available for selection.")
    return max(records, key=lambda item: item.get(score_key, 0.0))


def _should_stop(verification: dict[str, Any], config: StrategyConfig) -> bool:
    if not config.early_stop:
        return False
    return bool(verification.get("satisfied")) or float(verification.get("mean_score", 0.0)) >= config.stop_score


def _budget_continuation_prompt(target_prompt: str, verification: dict[str, Any]) -> str:
    failed = [item["question"] for item in verification.get("checks", []) if item.get("score", 0) < 1]
    if failed:
        return (
            "Make a targeted edit that fixes these remaining constraints while preserving all correct content: "
            + "; ".join(failed)
        )
    return (
        "Make a minimal quality and clarity pass while preserving every visible constraint in this target prompt: "
        + target_prompt
    )


def _first_step_prompt(target_prompt: str, step_prompt: str) -> str:
    return (
        f"Create the first construction stage for this target image: {target_prompt}\n"
        f"Current stage instruction: {step_prompt}\n"
        "Use stable framing and leave room for remaining required details."
    )


def _step_edit_prompt(target_prompt: str, step_prompt: str) -> str:
    return (
        f"Edit the image toward the full target: {target_prompt}\n"
        f"Apply this construction step now: {step_prompt}\n"
        "Preserve all correct existing content unless it conflicts with the target."
    )


def strategy_config_dict(config: StrategyConfig) -> dict[str, Any]:
    return asdict(config)
