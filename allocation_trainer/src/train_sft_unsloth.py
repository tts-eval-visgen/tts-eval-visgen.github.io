#!/usr/bin/env python3
"""
Experiment 1: SFT only (Qwen3.5-2B + LoRA, Unsloth).

Usage:
  python3 sft/train_sft_unsloth.py \
      --train-file sft/data/sft_train.jsonl \
      --val-file   sft/data/sft_val.jsonl \
      --output-dir sft/runs/sft_only \
      --num-epochs 3
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Union

# unsloth must come first to apply its patches.
from unsloth import FastLanguageModel  # noqa: F401
from unsloth.chat_templates import train_on_responses_only

import torch
from datasets import Dataset
from transformers import TrainerCallback, TrainerControl, TrainerState
from trl import SFTTrainer, SFTConfig

# Local helpers.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import build_chat  # noqa: E402
from eval_allocation import append_val_log, evaluate, load_val_rows  # noqa: E402


def parse_gradient_checkpointing(value: str) -> Union[bool, str]:
    value = value.strip().lower()
    if value in {"none", "false", "0", "off", "no"}:
        return False
    if value in {"unsloth", "true", "1", "on", "yes"}:
        return "unsloth"
    raise argparse.ArgumentTypeError("expected one of: none, false, unsloth, true")


def load_jsonl(path: str) -> List[dict]:
    out: List[dict] = []
    with open(path) as f:
        for line in f:
            out.append(json.loads(line))
    return out


def build_hf_dataset(rows: List[dict], tokenizer) -> Dataset:
    """Apply Qwen3.5 chat template (non-thinking) to each (prompt, budget, config) row."""
    def render(ex):
        msgs = build_chat(ex["prompt"], int(ex["budget"]), assistant_completion=ex["config"])
        text = tokenizer.apply_chat_template(
            msgs,
            tokenize=False,
            add_generation_prompt=False,
            enable_thinking=False,
        )
        return {"text": text}

    ds = Dataset.from_list(rows)
    ds = ds.map(render, remove_columns=[c for c in ds.column_names if c != "text"], num_proc=1)
    return ds


class PeriodicValGenEval(TrainerCallback):
    """Run greedy-generation eval on the val set every N steps + at train end."""

    def __init__(
        self,
        tokenizer,
        val_rows: List[dict],
        out_dir: str,
        max_rows: int = 256,
        every_steps: int = 100,
        final_max_rows: Optional[int] = None,
        best_metric: str = "val_env_tied_best_acc",
        batch_size: int = 64,
    ):
        self.tokenizer = tokenizer
        self.val_rows = val_rows
        self.out_dir = out_dir
        self.max_rows = max_rows if max_rows and max_rows > 0 else len(val_rows)
        self.every_steps = every_steps
        self.final_max_rows = final_max_rows or len(val_rows)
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

    def _run(self, trainer_model, step: int, max_rows: int) -> Dict[str, float]:
        device = next(trainer_model.parameters()).device
        return evaluate(
            trainer_model,
            self.tokenizer,
            self.val_rows,
            device=device,
            max_rows=max_rows,
            batch_size=self.batch_size,
        )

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
        append_val_log(os.path.join(self.out_dir, "val_metrics.jsonl"), state.global_step, m)
        self._maybe_save_best(model, state.global_step, m)

    def on_train_end(self, args, state: TrainerState, control: TrainerControl, **kwargs):
        if args.process_index != 0:
            return
        model = kwargs.get("model")
        if model is None:
            return
        m = self._run(model, state.global_step, self.final_max_rows)
        print(f"[val final step={state.global_step}] {m}")
        append_val_log(
            os.path.join(self.out_dir, "val_metrics.jsonl"), state.global_step, {**m, "final": 1.0}
        )
        self._maybe_save_best(model, state.global_step, m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="unsloth/Qwen3.5-2B")
    ap.add_argument("--train-file", default="data/sft_train.jsonl")
    ap.add_argument("--val-file", default="data/sft_val.jsonl")
    ap.add_argument("--output-dir", default="runs/sft_only")
    ap.add_argument("--resume-from-checkpoint", default=None, help="HF trainer checkpoint directory to resume optimizer/scheduler state from.")
    ap.add_argument("--max-seq-length", type=int, default=768)
    ap.add_argument("--per-device-batch-size", type=int, default=8)
    ap.add_argument("--grad-accum", type=int, default=2)
    ap.add_argument("--num-epochs", type=float, default=3.0)
    ap.add_argument("--learning-rate", type=float, default=2e-4)
    ap.add_argument("--warmup-ratio", type=float, default=0.05)
    ap.add_argument("--weight-decay", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--logging-steps", type=int, default=20)
    ap.add_argument("--save-steps", type=int, default=200)
    ap.add_argument("--val-eval-steps", type=int, default=100)
    ap.add_argument("--val-eval-rows", type=int, default=200, help="Rows for periodic validation; <=0 means full validation.")
    ap.add_argument("--val-batch-size", type=int, default=64, help="Batch size for validation generation.")
    ap.add_argument("--best-metric", default="val_env_tied_best_acc")
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--lora-alpha", type=int, default=16)
    ap.add_argument("--lora-dropout", type=float, default=0.0)
    ap.add_argument(
        "--gradient-checkpointing",
        type=parse_gradient_checkpointing,
        default=False,
        help="LoRA gradient checkpointing mode. Use 'unsloth' on memory-constrained GPUs; default is off for H200 runs.",
    )
    ap.add_argument("--full-finetuning", action="store_true", default=False,
                    help="Skip LoRA and do full fine-tuning (not recommended for this task).")
    ap.add_argument("--no-resp-mask", action="store_true", default=False,
                    help="Skip train_on_responses_only wrapping (train on all tokens).")
    ap.add_argument("--save-merged-16bit", action="store_true", default=False,
                    help="After training, save a merged 16bit model dir (adds ~4GB). "
                         "LoRA adapter is always saved regardless.")
    args = ap.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    with open(os.path.join(args.output_dir, "launch_args.json"), "w") as f:
        json.dump(vars(args), f, indent=2)

    print(f"[load] model={args.model}")
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model,
        max_seq_length=args.max_seq_length,
        load_in_4bit=False,
        load_in_16bit=True,   # bf16
        full_finetuning=args.full_finetuning,
    )
    if not args.full_finetuning:
        print(f"[lora] r={args.lora_r} alpha={args.lora_alpha}")
        model = FastLanguageModel.get_peft_model(
            model,
            r=args.lora_r,
            target_modules=[
                "q_proj", "k_proj", "v_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            lora_alpha=args.lora_alpha,
            lora_dropout=args.lora_dropout,
            bias="none",
            use_gradient_checkpointing=args.gradient_checkpointing,
            random_state=args.seed,
            max_seq_length=args.max_seq_length,
        )

    # Ensure pad token exists.
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    train_rows = load_jsonl(args.train_file)
    val_rows = load_val_rows(args.val_file)
    print(f"[data] train rows={len(train_rows)}, val rows={len(val_rows)}")

    train_ds = build_hf_dataset(train_rows, tokenizer)

    trainer = SFTTrainer(
        model=model,
        train_dataset=train_ds,
        tokenizer=tokenizer,
        args=SFTConfig(
            dataset_text_field="text",
            max_seq_length=args.max_seq_length,
            per_device_train_batch_size=args.per_device_batch_size,
            gradient_accumulation_steps=args.grad_accum,
            num_train_epochs=args.num_epochs,
            learning_rate=args.learning_rate,
            warmup_ratio=args.warmup_ratio,
            weight_decay=args.weight_decay,
            bf16=True,
            logging_steps=args.logging_steps,
            save_strategy="steps",
            save_steps=args.save_steps,
            save_total_limit=3,
            output_dir=args.output_dir,
            optim="adamw_8bit",
            seed=args.seed,
            report_to=[],
            dataset_num_proc=1,
            packing=False,
        ),
    )

    # Train only on the assistant response tokens (not the system+user portion).
    if not args.no_resp_mask:
        trainer = train_on_responses_only(
            trainer,
            instruction_part="<|im_start|>user\n",
            response_part="<|im_start|>assistant\n",
        )

    trainer.add_callback(
        PeriodicValGenEval(
            tokenizer=tokenizer,
            val_rows=val_rows,
            out_dir=args.output_dir,
            max_rows=args.val_eval_rows,
            every_steps=args.val_eval_steps,
            final_max_rows=len(val_rows),
            best_metric=args.best_metric,
            batch_size=args.val_batch_size,
        )
    )

    print("[train] start")
    trainer.train(resume_from_checkpoint=args.resume_from_checkpoint)
    print("[train] done; saving model")

    # Save: LoRA adapter + tokenizer + also a merged-16bit folder for quick inference.
    lora_dir = os.path.join(args.output_dir, "lora")
    model.save_pretrained(lora_dir)
    tokenizer.save_pretrained(lora_dir)
    print(f"[save] LoRA adapter -> {lora_dir}")

    merged_dir = os.path.join(args.output_dir, "merged_16bit")
    if args.save_merged_16bit:
        try:
            model.save_pretrained_merged(merged_dir, tokenizer, save_method="merged_16bit")
            print(f"[save] merged 16bit -> {merged_dir}")
        except Exception as e:
            print(f"[save] merged save failed: {e}")
    else:
        print("[save] skipped merged_16bit (pass --save-merged-16bit to enable; adds ~4GB)")


if __name__ == "__main__":
    main()
