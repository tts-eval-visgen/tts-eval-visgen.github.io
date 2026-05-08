#!/usr/bin/env python3
"""
Inference CLI for a trained allocation model.

Loads a LoRA adapter on top of Qwen3.5-2B (or a merged-16bit model directory),
applies the exact chat template used in training, and prints the predicted
allocation along with the raw completion.

Examples:
  # Inference from a LoRA adapter dir
  python3 sft/infer_allocation.py \
    --base unsloth/Qwen3.5-2B \
    --adapter sft/runs/sft_only/lora \
    --prompt "a cat and a dog sitting on a red couch, with a window behind them" \
    --budget 8

  # Inference from a merged full-precision dir
  python3 sft/infer_allocation.py \
    --model-dir sft/runs/sft_only/merged_16bit \
    --prompt "..." \
    --budget 8
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from unsloth import FastLanguageModel  # noqa: F401

import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import ALLOC_RX, build_chat, parse_allocation  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--adapter", help="Path to LoRA adapter dir (pair with --base).")
    g.add_argument("--model-dir", help="Path to a merged / full model dir (no adapter).")
    ap.add_argument("--base", default="unsloth/Qwen3.5-2B")
    ap.add_argument("--max-seq-length", type=int, default=768)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--budget", type=int, required=True)
    ap.add_argument("--max-new-tokens", type=int, default=16)
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--temperature", type=float, default=0.7)
    args = ap.parse_args()

    if args.model_dir:
        print(f"[load] merged model dir {args.model_dir}")
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name=args.model_dir,
            max_seq_length=args.max_seq_length,
            load_in_4bit=False,
            load_in_16bit=True,
            full_finetuning=False,
            fast_inference=False,
        )
    else:
        print(f"[load] base {args.base} with LoRA {args.adapter}")
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name=args.base,
            max_seq_length=args.max_seq_length,
            load_in_4bit=False,
            load_in_16bit=True,
            fast_inference=False,
        )
        model.load_adapter(args.adapter)

    FastLanguageModel.for_inference(model)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    msgs = build_chat(args.prompt, args.budget, assistant_completion=None)
    text = tokenizer.apply_chat_template(
        msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    # Qwen3.5 is VLM-capable, but this allocation task is text-only. Use the
    # underlying tokenizer so the processor never tries to load images.
    text_tok = getattr(tokenizer, "tokenizer", tokenizer)
    enc = text_tok(text, return_tensors="pt").to(model.device)
    out = model.generate(
        **enc,
        max_new_tokens=args.max_new_tokens,
        do_sample=args.sample,
        temperature=args.temperature if args.sample else 1.0,
        pad_token_id=text_tok.pad_token_id,
        eos_token_id=text_tok.eos_token_id,
    )
    gen = text_tok.decode(out[0][enc["input_ids"].size(1):], skip_special_tokens=True).strip()
    parsed = parse_allocation(gen)
    result = {
        "prompt": args.prompt,
        "budget": args.budget,
        "raw_completion": gen,
    }
    if parsed is not None:
        N, M = parsed
        result.update(
            {
                "allocation": f"{N}i_{M}p",
                "iter_steps": N,
                "parallel_branches": M,
                "budget_used": N * M,
                "budget_valid": (N * M == args.budget and N >= 1 and M >= 1),
            }
        )
    else:
        result.update({"allocation": None, "budget_valid": False})
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
