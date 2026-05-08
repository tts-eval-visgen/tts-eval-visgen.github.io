#!/usr/bin/env python3
"""
Experiment 2 & 3: GRPO (reinforcement learning) on the allocation task.

Shared reward:
  reward = candidate_scores[pred] if pred parses, pred respects N*M == budget,
           and pred is in the pre-computed reward table for this prompt;
           else 0.

Can start from:
  - base unsloth/Qwen3.5-2B             -> Experiment 2 (RL only)
  - a SFT LoRA checkpoint (--resume-lora)-> Experiment 3 (SFT cold-start, then RL)

Unsloth constraint: fast vLLM inference is disabled for Qwen3.5 GRPO
(see https://unsloth.ai/docs/models/qwen3.5/fine-tune).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from typing import Dict, List, Optional, Union

# unsloth imports first
from unsloth import FastLanguageModel, PatchFastRL  # noqa: F401

import torch
from datasets import Dataset
from peft import PeftModel
from transformers import TrainerCallback, TrainerControl, TrainerState
from trl import GRPOConfig, GRPOTrainer

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import (  # noqa: E402
    ALLOC_RX,
    build_chat,
    is_tied_best,
    parse_allocation,
    reward_from_candidate,
)
from eval_allocation import append_val_log, evaluate, load_val_rows  # noqa: E402


# Patch TRL's GRPO trainer for Unsloth. Required once at import time.
PatchFastRL("GRPO", None)


def parse_gradient_checkpointing(value: str) -> Union[bool, str]:
    value = value.strip().lower()
    if value in {"none", "false", "0", "off", "no"}:
        return False
    if value in {"unsloth", "true", "1", "on", "yes"}:
        return "unsloth"
    raise argparse.ArgumentTypeError("expected one of: none, false, unsloth, true")


def load_jsonl(path: str) -> List[dict]:
    rows = []
    with open(path) as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def to_grpo_dataset(rows: List[dict], tokenizer) -> Dataset:
    """Each row becomes a prompt-only example; reward comes from candidate_scores."""
    def render(ex):
        raw_scores = ex.get("candidate_scores") or ex.get("rewards") or {}
        candidate_scores = {
            str(k): float(v)
            for k, v in raw_scores.items()
            if v is not None
        }
        msgs = build_chat(ex["prompt"], int(ex["budget"]), assistant_completion=None)
        text = tokenizer.apply_chat_template(
            msgs,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        # keep all the info the reward function needs
        return {
            "prompt": text,
            "orig_prompt": ex["prompt"],
            "budget": int(ex["budget"]),
            "target_config": ex.get("config"),
            "candidate_scores_json": json.dumps(candidate_scores),
        }

    ds = Dataset.from_list(rows)
    ds = ds.map(render, num_proc=1)
    return ds


def make_reward_fns(
    validity_penalty: float = -0.1,
    format_bonus: float = 0.05,
    length_penalty_start: int = 16,
    length_penalty_scale: float = 0.01,
):
    """
    GRPO uses a list of reward functions; final reward is their sum.
    We split the reward into parts so we can see each contribution in logs.
    """

    def reward_quality(completions, budget, candidate_scores_json, **kwargs):
        rewards = []
        for comp, B, cs_json in zip(completions, budget, candidate_scores_json):
            text = comp if isinstance(comp, str) else comp[0]["content"] if comp else ""
            cs = json.loads(cs_json) if cs_json else {}
            r = reward_from_candidate(text, cs, int(B), valid_penalty=validity_penalty)
            rewards.append(float(r))
        return rewards

    def reward_format(completions, **kwargs):
        """Small bonus for outputting exactly 'Ni_Mp' with minimal extra tokens."""
        rewards = []
        for comp in completions:
            text = comp if isinstance(comp, str) else comp[0]["content"] if comp else ""
            if re.fullmatch(r"\s*\d+i_\d+p\s*", text) is None:
                rewards.append(0.0)
                continue
            rewards.append(format_bonus)
        return rewards

    return [reward_quality, reward_format]


def trainable_parameter_summary(model) -> Dict[str, int]:
    trainable = 0
    total = 0
    for p in model.parameters():
        n = p.numel()
        total += n
        if p.requires_grad:
            trainable += n
    return {"trainable": trainable, "total": total}


class PeriodicValGenEval(TrainerCallback):
    def __init__(
        self,
        tokenizer,
        val_rows: List[dict],
        out_dir: str,
        max_rows: int = 200,
        every_steps: int = 100,
        best_metric: str = "val_env_tied_best_acc",
        batch_size: int = 64,
    ):
        self.tokenizer = tokenizer
        self.val_rows = val_rows
        self.out_dir = out_dir
        self.max_rows = max_rows if max_rows and max_rows > 0 else len(val_rows)
        self.every_steps = every_steps
        self.best_metric = best_metric
        self.batch_size = batch_size
        self.best_value: Optional[float] = None
        os.makedirs(out_dir, exist_ok=True)
        best_metrics_path = os.path.join(out_dir, "best_metrics.json")
        if os.path.exists(best_metrics_path):
            with open(best_metrics_path) as f:
                previous = json.load(f)
            previous_value = previous.get(best_metric)
            if previous_value is None and previous.get("metric") == best_metric:
                previous_value = previous.get("value")
            if previous_value is not None:
                self.best_value = float(previous_value)
                print(f"[best] existing {best_metric}={self.best_value:.4f}")

    def _run(self, model, step: int, max_rows: int):
        device = next(model.parameters()).device
        m = evaluate(
            model,
            self.tokenizer,
            self.val_rows,
            device=device,
            max_rows=max_rows,
            batch_size=self.batch_size,
        )
        append_val_log(os.path.join(self.out_dir, "val_metrics.jsonl"), step, m)
        return m

    def _maybe_save_best(self, model, step: int, metrics: Dict[str, float]) -> None:
        metric_name = self.best_metric
        value = metrics.get(metric_name)
        if value is None:
            metric_name = "val_mean_reward"
            value = metrics.get(metric_name)
        if value is None:
            return
        value = float(value)
        if self.best_value is not None and value <= self.best_value:
            return
        self.best_value = value
        best_dir = os.path.join(self.out_dir, "best_lora")
        model.save_pretrained(best_dir)
        self.tokenizer.save_pretrained(best_dir)
        with open(os.path.join(self.out_dir, "best_metrics.json"), "w") as f:
            json.dump({"global_step": step, "metric": metric_name, "value": value, **metrics}, f, indent=2)
        print(f"[best] step={step} {metric_name}={value:.4f} -> {best_dir}")

    def on_step_end(self, args, state: TrainerState, control: TrainerControl, **kwargs):
        if state.global_step == 0 or state.global_step % self.every_steps != 0:
            return
        if args.process_index != 0:
            return
        model = kwargs.get("model")
        if model is None:
            return
        m = self._run(model, state.global_step, self.max_rows)
        print(f"[val step={state.global_step}] {m}")
        self._maybe_save_best(model, state.global_step, m)

    def on_train_end(self, args, state: TrainerState, control: TrainerControl, **kwargs):
        if args.process_index != 0:
            return
        model = kwargs.get("model")
        if model is None:
            return
        m = self._run(model, state.global_step, len(self.val_rows))
        print(f"[val final] {m}")
        self._maybe_save_best(model, state.global_step, m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="unsloth/Qwen3.5-2B")
    ap.add_argument(
        "--resume-lora",
        default=None,
        help="Path to a LoRA adapter from SFT to initialize from (Experiment 3).",
    )
    ap.add_argument("--train-file", default="data/rl_train.jsonl")
    ap.add_argument("--val-file", default="data/rl_val.jsonl")
    ap.add_argument("--output-dir", default="runs/rl_only")
    ap.add_argument("--resume-from-checkpoint", default=None, help="HF trainer checkpoint directory to resume optimizer/scheduler state from.")
    ap.add_argument("--max-seq-length", type=int, default=768)
    ap.add_argument("--max-prompt-length", type=int, default=512)
    ap.add_argument("--max-completion-length", type=int, default=32)
    ap.add_argument("--per-device-batch-size", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=2)
    ap.add_argument("--num-generations", type=int, default=8)
    ap.add_argument("--num-train-epochs", type=float, default=3.0)
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--learning-rate", type=float, default=5e-6)
    ap.add_argument("--kl-beta", type=float, default=0.04)
    ap.add_argument("--warmup-ratio", type=float, default=0.05)
    ap.add_argument("--temperature", type=float, default=0.9)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--logging-steps", type=int, default=5)
    ap.add_argument("--save-steps", type=int, default=100)
    ap.add_argument("--val-eval-steps", type=int, default=50)
    ap.add_argument("--val-eval-rows", type=int, default=200, help="Rows for periodic validation; <=0 means full validation.")
    ap.add_argument("--val-batch-size", type=int, default=64, help="Batch size for validation generation.")
    ap.add_argument("--best-metric", default="val_env_tied_best_acc")
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--lora-alpha", type=int, default=16)
    ap.add_argument(
        "--gradient-checkpointing",
        type=parse_gradient_checkpointing,
        default=False,
        help="LoRA gradient checkpointing mode. Use 'unsloth' on memory-constrained GPUs; default is off for H200 runs.",
    )
    ap.add_argument("--validity-penalty", type=float, default=-0.1)
    ap.add_argument("--format-bonus", type=float, default=0.05)
    args = ap.parse_args()

    world_size = int(os.environ.get("WORLD_SIZE", "1"))
    global_batch = args.per_device_batch_size * world_size
    if global_batch % args.num_generations != 0:
        raise ValueError(
            f"GRPO requires global batch size divisible by num_generations; "
            f"got per_device_batch_size={args.per_device_batch_size}, "
            f"WORLD_SIZE={world_size}, global_batch={global_batch}, "
            f"num_generations={args.num_generations}."
        )

    os.makedirs(args.output_dir, exist_ok=True)
    with open(os.path.join(args.output_dir, "launch_args.json"), "w") as f:
        json.dump(vars(args), f, indent=2)

    print(f"[load] base model={args.model}")
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model,
        max_seq_length=args.max_seq_length,
        load_in_4bit=False,
        load_in_16bit=True,
        fast_inference=False,   # required for Qwen3.5 GRPO
    )

    if args.resume_lora:
        print(f"[load] resuming LoRA from {args.resume_lora}")
        model = PeftModel.from_pretrained(model, args.resume_lora, is_trainable=True)
    else:
        print("[lora] fresh LoRA adapter")
        model = FastLanguageModel.get_peft_model(
            model,
            r=args.lora_r,
            target_modules=[
                "q_proj", "k_proj", "v_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            lora_alpha=args.lora_alpha,
            lora_dropout=0.0,
            bias="none",
            use_gradient_checkpointing=args.gradient_checkpointing,
            random_state=args.seed,
            max_seq_length=args.max_seq_length,
        )

    params = trainable_parameter_summary(model)
    print(f"[params] trainable={params['trainable']:,} total={params['total']:,}")
    if params["trainable"] == 0:
        raise RuntimeError("No trainable parameters found; check LoRA adapter loading.")

    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    train_rows = load_jsonl(args.train_file)
    val_rows = load_val_rows(args.val_file)
    print(f"[data] train={len(train_rows)}, val={len(val_rows)}")

    train_ds = to_grpo_dataset(train_rows, tokenizer)

    reward_fns = make_reward_fns(
        validity_penalty=args.validity_penalty,
        format_bonus=args.format_bonus,
    )

    cfg = GRPOConfig(
        output_dir=args.output_dir,
        per_device_train_batch_size=args.per_device_batch_size,
        gradient_accumulation_steps=args.grad_accum,
        num_train_epochs=args.num_train_epochs,
        max_steps=args.max_steps,
        learning_rate=args.learning_rate,
        warmup_ratio=args.warmup_ratio,
        logging_steps=args.logging_steps,
        save_strategy="steps",
        save_steps=args.save_steps,
        save_total_limit=3,
        bf16=True,
        seed=args.seed,
        report_to=[],
        num_generations=args.num_generations,
        max_prompt_length=args.max_prompt_length,
        max_completion_length=args.max_completion_length,
        temperature=args.temperature,
        top_p=args.top_p,
        beta=args.kl_beta,
        remove_unused_columns=False,
    )

    trainer = GRPOTrainer(
        model=model,
        args=cfg,
        train_dataset=train_ds,
        processing_class=tokenizer,
        reward_funcs=reward_fns,
    )

    trainer.add_callback(
        PeriodicValGenEval(
            tokenizer=tokenizer,
            val_rows=val_rows,
            out_dir=args.output_dir,
            max_rows=args.val_eval_rows,
            every_steps=args.val_eval_steps,
            best_metric=args.best_metric,
            batch_size=args.val_batch_size,
        )
    )

    print("[train] start")
    trainer.train(resume_from_checkpoint=args.resume_from_checkpoint)
    print("[train] done")

    lora_dir = os.path.join(args.output_dir, "lora")
    model.save_pretrained(lora_dir)
    tokenizer.save_pretrained(lora_dir)
    print(f"[save] LoRA adapter -> {lora_dir}")


if __name__ == "__main__":
    main()
