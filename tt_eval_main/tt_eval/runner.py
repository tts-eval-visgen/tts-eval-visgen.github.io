from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .components import FeedbackProvider, Planner, QuestionGenerator, QuestionVerifier
from .image_backends import build_image_backend
from .json_utils import ensure_dir_symlink, now_run_name, slugify, write_json
from .llm_clients import build_chat_client
from .strategies import StrategyConfig, StrategyContext, run_strategy, strategy_config_dict


DEFAULT_QWEN_VL_MODEL = "Qwen/Qwen3-VL-30B-A3B-Instruct"
DEFAULT_T2I_MODEL = "Qwen/Qwen-Image-2512"
DEFAULT_I2I_MODEL = "Qwen/Qwen-Image-Edit-2511"
DEFAULT_SYMLINK_ROOT = "tt_eval_main/tt_eval_run_links"


@dataclass
class ProviderSettings:
    llm_provider: str
    llm_model: str
    llm_base_url: str | None
    llm_api_key_env: str | None
    question_provider: str | None
    question_model: str | None
    question_base_url: str | None
    planner_provider: str | None
    planner_model: str | None
    planner_base_url: str | None
    tt_verifier_provider: str
    tt_verifier_model: str
    tt_verifier_base_url: str | None
    feedback_provider: str | None
    feedback_model: str | None
    feedback_base_url: str | None
    final_verifier_provider: str
    final_verifier_model: str
    final_verifier_base_url: str | None
    image_provider: str
    image_model: str | None
    image_api_key_env: str | None
    t2i_base_url: str
    i2i_base_url: str
    t2i_model: str
    i2i_model: str


def run_prompt(args: argparse.Namespace) -> dict[str, Any]:
    prompt = _read_prompt(args)
    run_name = args.run_name or f"{now_run_name()}_{slugify(prompt, 40)}"
    output_root = Path(args.output_root)
    run_dir = output_root / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    provider_settings = _provider_settings_from_args(args)
    strategy_config = _strategy_config_from_args(args)
    selected_strategies = _parse_strategies(args.strategies)
    model_details = _resolved_model_details(provider_settings)
    _log(args, f"[run] run_dir={run_dir}")
    _log(args, f"[run] symlink_root={args.symlink_root}")
    _log(args, f"[run] strategies={', '.join(selected_strategies)}")
    _log(args, "[run] providers/models:")
    for component, details in model_details.items():
        _log(args, f"  - {component}: {details}")
    write_json(
        run_dir / "config.json",
        {
            "prompt": prompt,
            "strategies": selected_strategies,
            "providers": asdict(provider_settings),
            "resolved_models": model_details,
            "strategy_config": strategy_config_dict(strategy_config),
        },
    )

    image_backend = build_image_backend(
        provider=provider_settings.image_provider,
        t2i_base_url=provider_settings.t2i_base_url,
        i2i_base_url=provider_settings.i2i_base_url,
        t2i_model=provider_settings.t2i_model,
        i2i_model=provider_settings.i2i_model,
        image_model=provider_settings.image_model,
        api_key_env=provider_settings.image_api_key_env,
        timeout=args.timeout,
    )
    if args.wait_for_servers:
        _log(args, "[run] waiting for image backend health")
        _wait_for_image_backend(image_backend, args.wait_timeout_sec)
        _log(args, "[run] image backend healthy")

    question_llm = _build_component_client(
        provider_settings.question_provider,
        provider_settings.question_model,
        provider_settings.question_base_url,
        provider_settings,
        args.timeout,
    )
    planner_llm = _build_component_client(
        provider_settings.planner_provider,
        provider_settings.planner_model,
        provider_settings.planner_base_url,
        provider_settings,
        args.timeout,
    )
    tt_verifier_llm = build_chat_client(
        provider=provider_settings.tt_verifier_provider,
        model=provider_settings.tt_verifier_model,
        base_url=provider_settings.tt_verifier_base_url,
        api_key_env=provider_settings.llm_api_key_env,
        timeout=args.timeout,
    )
    feedback_llm = _build_feedback_client(provider_settings, args.timeout)
    final_verifier_llm = build_chat_client(
        provider=provider_settings.final_verifier_provider,
        model=provider_settings.final_verifier_model,
        base_url=provider_settings.final_verifier_base_url,
        api_key_env=provider_settings.llm_api_key_env,
        timeout=args.timeout,
    )
    if args.wait_for_servers:
        _log(args, "[run] waiting for LLM/VLM health")
        _wait_for_llms([question_llm, planner_llm, tt_verifier_llm, feedback_llm, final_verifier_llm], args.wait_timeout_sec)
        _log(args, "[run] LLM/VLM clients healthy")

    _log(args, "[questions] generating verifier questions")
    question_generator = QuestionGenerator(question_llm)
    question_payload = question_generator.generate(prompt)
    questions = question_payload["questions"]
    write_json(run_dir / "questions.json", question_payload)
    _log(args, f"[questions] {len(questions)} questions")
    for index, question in enumerate(questions, start=1):
        _log(args, f"  {index}. {question}")

    context = StrategyContext(
        prompt=prompt,
        questions=questions,
        image_backend=image_backend,
        tt_verifier=QuestionVerifier(tt_verifier_llm, name="test_time_verifier"),
        feedback_provider=FeedbackProvider(feedback_llm, name="feedback"),
        planner=Planner(planner_llm),
        final_verifier=QuestionVerifier(final_verifier_llm, name="final_verifier"),
        config=strategy_config,
    )

    strategy_summaries = []
    for strategy in selected_strategies:
        started = time.time()
        summary = run_strategy(strategy, context, run_dir / "strategies")
        summary["elapsed_sec"] = round(time.time() - started, 3)
        strategy_summaries.append(summary)
        write_json(run_dir / "latest_summary.json", {"completed": strategy_summaries})
        _log(
            args,
            f"[strategy] done {summary['strategy']} final_score={summary.get('final_score')} final_image={summary.get('final_image')}",
        )

    best_summary = max(strategy_summaries, key=lambda item: item.get("final_score", 0.0)) if strategy_summaries else None
    aggregate = {
        "prompt": prompt,
        "questions": questions,
        "run_dir": str(run_dir),
        "selected_strategies": selected_strategies,
        "providers": asdict(provider_settings),
        "resolved_models": model_details,
        "strategy_config": strategy_config_dict(strategy_config),
        "strategies": strategy_summaries,
        "best_strategy": best_summary["strategy"] if best_summary else None,
        "best_final_image": best_summary["final_image"] if best_summary else None,
        "best_final_score": best_summary["final_score"] if best_summary else None,
    }
    write_json(run_dir / "summary.json", aggregate)
    symlink_root = Path(args.symlink_root)
    symlink_path = ensure_dir_symlink(run_dir, symlink_root, run_name)
    aggregate["symlink_path"] = str(symlink_path)
    write_json(run_dir / "summary.json", aggregate)
    print(
        json.dumps(
            {
                "summary_path": str(run_dir / "summary.json"),
                "symlink_path": str(symlink_path),
                "best_strategy": aggregate["best_strategy"],
                "best_final_score": aggregate["best_final_score"],
                "best_final_image": aggregate["best_final_image"],
            },
            indent=2,
        ),
        flush=True,
    )
    return aggregate


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run modular test-time image-generation strategies.")
    parser.add_argument("--prompt")
    parser.add_argument("--prompt-file")
    parser.add_argument("--run-name")
    parser.add_argument("--output-root", default="tt_eval_main/tt_eval_runs")
    parser.add_argument("--symlink-root", default=DEFAULT_SYMLINK_ROOT)
    parser.add_argument(
        "--strategies",
        default="sampler_depth,parallel_sampling,step_by_step,iterative_refinement,hybrid_breadth_depth",
        help="Comma-separated strategies: sampler_depth, parallel_sampling, step_by_step, iterative_refinement, hybrid_breadth_depth.",
    )
    parser.add_argument("--size", default="1024x1024", help="Output image size sent to the image backend.")
    parser.add_argument("--generation-steps", type=int, default=50, help="Qwen T2I num_inference_steps for normal generation calls.")
    parser.add_argument("--sampler-depth-steps", type=int, default=100, help="Qwen T2I num_inference_steps for the sampler_depth strategy.")
    parser.add_argument("--edit-steps", type=int, default=50, help="Qwen edit num_inference_steps for image editing calls.")
    parser.add_argument("--true-cfg-scale", type=float, default=5.0, help="Qwen true_cfg_scale/edit guidance scale.")
    parser.add_argument("--seed", type=int, default=42, help="Base seed; strategies add deterministic offsets for candidates/steps.")
    parser.add_argument("--num-parallel", type=int, default=4, help="Number of candidates for parallel_sampling.")
    parser.add_argument("--parallel-workers", type=int, default=1, help="Thread workers for parallel image requests.")
    parser.add_argument("--max-plan-steps", type=int, default=8, help="Maximum planner construction steps for step_by_step.")
    parser.add_argument("--max-iterative-steps", type=int, default=8, help="Maximum images/verification rounds for iterative_refinement.")
    parser.add_argument("--hybrid-parallel", type=int, default=4, help="Initial candidate count for hybrid_breadth_depth.")
    parser.add_argument("--hybrid-top-k", type=int, default=1, help="Number of top hybrid initial candidates to refine.")
    parser.add_argument("--hybrid-refine-steps", type=int, default=4, help="Maximum edit depth per selected hybrid branch.")
    parser.add_argument("--stop-score", type=float, default=1.0, help="Early-stop verifier mean score threshold.")
    parser.add_argument("--no-early-stop", action="store_true", help="Spend the configured iterative/hybrid depth budget even if the verifier is satisfied.")
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--wait-for-servers", action="store_true")
    parser.add_argument("--wait-timeout-sec", type=int, default=1800)
    parser.add_argument("--quiet", action="store_true", help="Only print the final JSON result.")

    parser.add_argument("--llm-provider", default="local_openai")
    parser.add_argument("--llm-model", default=DEFAULT_QWEN_VL_MODEL)
    parser.add_argument("--llm-base-url", default="http://127.0.0.1:8010/v1")
    parser.add_argument("--llm-api-key-env", default=None)
    parser.add_argument("--question-provider", default=None)
    parser.add_argument("--question-model", default=None)
    parser.add_argument("--question-base-url", default=None)
    parser.add_argument("--planner-provider", default=None)
    parser.add_argument("--planner-model", default=None)
    parser.add_argument("--planner-base-url", default=None)
    parser.add_argument("--tt-verifier-provider", default="local_openai")
    parser.add_argument("--tt-verifier-model", default=DEFAULT_QWEN_VL_MODEL)
    parser.add_argument("--tt-verifier-base-url", default="http://127.0.0.1:8010/v1")
    parser.add_argument("--feedback-provider", default=None)
    parser.add_argument("--feedback-model", default=None)
    parser.add_argument("--feedback-base-url", default=None)
    parser.add_argument("--final-verifier-provider", default="local_openai")
    parser.add_argument("--final-verifier-model", default=DEFAULT_QWEN_VL_MODEL)
    parser.add_argument("--final-verifier-base-url", default="http://127.0.0.1:8010/v1")

    parser.add_argument(
        "--image-provider",
        default="qwen",
        help="Image backend: qwen, openai/gpt-image, gemini/nano-banana, or flux/http_proxy.",
    )
    parser.add_argument(
        "--image-model",
        default=None,
        help="Optional image model override. Defaults are provider-specific.",
    )
    parser.add_argument("--image-api-key-env", default=None)
    parser.add_argument("--t2i-base-url", default="http://127.0.0.1:8008")
    parser.add_argument("--i2i-base-url", default="http://127.0.0.1:8009")
    parser.add_argument("--t2i-model", default=DEFAULT_T2I_MODEL)
    parser.add_argument("--i2i-model", default=DEFAULT_I2I_MODEL)
    return parser


def main() -> None:
    run_prompt(build_arg_parser().parse_args())


def _provider_settings_from_args(args: argparse.Namespace) -> ProviderSettings:
    return ProviderSettings(
        llm_provider=args.llm_provider,
        llm_model=args.llm_model,
        llm_base_url=args.llm_base_url,
        llm_api_key_env=args.llm_api_key_env,
        question_provider=args.question_provider,
        question_model=args.question_model,
        question_base_url=args.question_base_url,
        planner_provider=args.planner_provider,
        planner_model=args.planner_model,
        planner_base_url=args.planner_base_url,
        tt_verifier_provider=args.tt_verifier_provider,
        tt_verifier_model=args.tt_verifier_model,
        tt_verifier_base_url=args.tt_verifier_base_url,
        feedback_provider=args.feedback_provider,
        feedback_model=args.feedback_model,
        feedback_base_url=args.feedback_base_url,
        final_verifier_provider=args.final_verifier_provider,
        final_verifier_model=args.final_verifier_model,
        final_verifier_base_url=args.final_verifier_base_url,
        image_provider=args.image_provider,
        image_model=args.image_model,
        image_api_key_env=args.image_api_key_env,
        t2i_base_url=args.t2i_base_url,
        i2i_base_url=args.i2i_base_url,
        t2i_model=args.t2i_model,
        i2i_model=args.i2i_model,
    )


def _strategy_config_from_args(args: argparse.Namespace) -> StrategyConfig:
    return StrategyConfig(
        size=args.size,
        generation_steps=args.generation_steps,
        sampler_depth_steps=args.sampler_depth_steps,
        edit_steps=args.edit_steps,
        true_cfg_scale=args.true_cfg_scale,
        seed=args.seed,
        num_parallel=args.num_parallel,
        parallel_workers=args.parallel_workers,
        max_plan_steps=args.max_plan_steps,
        max_iterative_steps=args.max_iterative_steps,
        hybrid_parallel=args.hybrid_parallel,
        hybrid_top_k=args.hybrid_top_k,
        hybrid_refine_steps=args.hybrid_refine_steps,
        stop_score=args.stop_score,
        early_stop=not args.no_early_stop,
        verbose=not args.quiet,
    )


def _build_component_client(
    provider: str | None,
    model: str | None,
    base_url: str | None,
    defaults: ProviderSettings,
    timeout: int,
):
    return build_chat_client(
        provider=provider or defaults.llm_provider,
        model=model or defaults.llm_model,
        base_url=base_url or defaults.llm_base_url,
        api_key_env=defaults.llm_api_key_env,
        timeout=timeout,
    )


def _build_feedback_client(defaults: ProviderSettings, timeout: int):
    return build_chat_client(
        provider=defaults.feedback_provider or defaults.llm_provider,
        model=defaults.feedback_model or defaults.llm_model,
        base_url=defaults.feedback_base_url or defaults.llm_base_url,
        api_key_env=defaults.llm_api_key_env,
        timeout=timeout,
    )


def _read_prompt(args: argparse.Namespace) -> str:
    if args.prompt_file:
        return Path(args.prompt_file).read_text(encoding="utf-8").strip()
    if args.prompt:
        return args.prompt.strip()
    raise SystemExit("Provide --prompt or --prompt-file.")


def _parse_strategies(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def _resolved_model_details(settings: ProviderSettings) -> dict[str, Any]:
    return {
        "question_breakdown_llm": _component_details(
            provider=settings.question_provider or settings.llm_provider,
            model=settings.question_model or settings.llm_model,
            base_url=settings.question_base_url or settings.llm_base_url,
        ),
        "planner_llm": _component_details(
            provider=settings.planner_provider or settings.llm_provider,
            model=settings.planner_model or settings.llm_model,
            base_url=settings.planner_base_url or settings.llm_base_url,
        ),
        "test_time_verifier": _component_details(
            provider=settings.tt_verifier_provider,
            model=settings.tt_verifier_model,
            base_url=settings.tt_verifier_base_url,
        ),
        "feedback_model": _component_details(
            provider=settings.feedback_provider or settings.llm_provider,
            model=settings.feedback_model or settings.llm_model,
            base_url=settings.feedback_base_url or settings.llm_base_url,
        ),
        "final_verifier": _component_details(
            provider=settings.final_verifier_provider,
            model=settings.final_verifier_model,
            base_url=settings.final_verifier_base_url,
        ),
        "image_generator_editor": {
            "provider": settings.image_provider,
            "image_model": settings.image_model,
            "t2i_model": settings.t2i_model,
            "i2i_model": settings.i2i_model,
            "t2i_base_url": settings.t2i_base_url,
            "i2i_base_url": settings.i2i_base_url,
        },
    }


def _component_details(*, provider: str, model: str, base_url: str | None) -> dict[str, Any]:
    return {"provider": provider, "model": model, "base_url": base_url}


def _log(args: argparse.Namespace, message: str) -> None:
    if not args.quiet:
        print(message, flush=True)


def _wait_for_image_backend(image_backend, timeout_sec: int) -> None:
    started = time.time()
    while time.time() - started < timeout_sec:
        health = image_backend.health()
        if all(health.values()):
            return
        time.sleep(5)
    raise RuntimeError(f"Image backend not healthy: {image_backend.health()}")


def _wait_for_llms(clients: list[Any], timeout_sec: int) -> None:
    started = time.time()
    while time.time() - started < timeout_sec:
        if all(client.health() for client in clients):
            return
        time.sleep(5)
    raise RuntimeError("One or more LLM/VLM clients did not become healthy.")
