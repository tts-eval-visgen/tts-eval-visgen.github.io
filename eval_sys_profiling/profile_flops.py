"""Measure real FLOPs for T2I, I2I, and VLM forward passes using
torch.utils.flop_counter.FlopCounterMode.

Loads each model's transformer/text-decoder subcomponent on GPU 7 and runs
a single forward pass at the actual experiment input shapes:
  - T2I: 512x512 (latent 64x64 → 1024 tokens), 1 step
  - I2I: 512x512 with conditioning latent (2048 tokens), 1 step
  - VLM verify: ~294 prompt tokens prefill
  - VLM feedback: ~316 prompt tokens prefill + 55 decoded tokens
"""

import os
os.environ["CUDA_VISIBLE_DEVICES"] = "7"
os.environ.setdefault("HF_HOME", os.path.expanduser("~/.cache/huggingface"))
os.environ.setdefault("HF_HUB_CACHE", os.path.join(os.environ["HF_HOME"], "hub"))

import gc
import json
import torch
from torch.utils.flop_counter import FlopCounterMode

DEVICE = "cuda:0"
DTYPE = torch.bfloat16


def free():
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.synchronize()


def count_flops(fn) -> float:
    """Run fn() inside FlopCounterMode and return total FLOPs."""
    counter = FlopCounterMode(display=False, depth=0)
    with counter:
        fn()
    return counter.get_total_flops()


# ─────────────────────────────────────────────────────────────────────────
# 1. T2I transformer forward pass
# ─────────────────────────────────────────────────────────────────────────
def profile_t2i():
    print("\n=== Profiling Qwen-Image-2512 (T2I) transformer ===", flush=True)
    from diffusers import QwenImageTransformer2DModel

    model = QwenImageTransformer2DModel.from_pretrained(
        "Qwen/Qwen-Image-2512",
        subfolder="transformer",
        torch_dtype=DTYPE,
    ).to(DEVICE).eval()

    # 512x512 image, VAE 8x → 64x64 latent, packed (patch=2) → 32x32 = 1024 tokens.
    H = W = 64
    P = 2
    seq_lat = (H // P) * (W // P)
    text_seq = 512
    in_channels = model.config.in_channels  # 64 (already packed)

    print(f"  latent_seq={seq_lat}  text_seq={text_seq}  in_channels={in_channels}", flush=True)

    hidden_states = torch.randn(1, seq_lat, in_channels, device=DEVICE, dtype=DTYPE)
    encoder_hidden_states = torch.randn(1, text_seq, 3584, device=DEVICE, dtype=DTYPE)
    encoder_hidden_states_mask = torch.ones(1, text_seq, dtype=torch.long, device=DEVICE)
    timestep = torch.tensor([1.0], device=DEVICE, dtype=DTYPE)
    img_shapes = [[(1, H // P, W // P)]]
    txt_seq_lens = [text_seq]

    def fwd():
        with torch.no_grad():
            return model(
                hidden_states=hidden_states,
                encoder_hidden_states=encoder_hidden_states,
                encoder_hidden_states_mask=encoder_hidden_states_mask,
                timestep=timestep,
                img_shapes=img_shapes,
                txt_seq_lens=txt_seq_lens,
                return_dict=False,
            )

    flops = count_flops(fwd)
    flops_t = flops / 1e12
    print(f"  Per-step FLOPs = {flops:,}  ({flops_t:.4f} TFLOPs)", flush=True)
    print(f"  Total at 50 steps  = {flops_t * 50:.2f} TFLOPs", flush=True)

    del model, hidden_states, encoder_hidden_states
    free()
    return flops_t


# ─────────────────────────────────────────────────────────────────────────
# 2. I2I transformer forward pass
# ─────────────────────────────────────────────────────────────────────────
def profile_i2i():
    print("\n=== Profiling Qwen-Image-Edit-2511 (I2I) transformer ===", flush=True)
    from diffusers import QwenImageTransformer2DModel

    model = QwenImageTransformer2DModel.from_pretrained(
        "Qwen/Qwen-Image-Edit-2511",
        subfolder="transformer",
        torch_dtype=DTYPE,
    ).to(DEVICE).eval()

    # I2I: noisy latent + cond latent concatenated = 2 × 1024 = 2048 tokens.
    H = W = 64
    P = 2
    seq_per = (H // P) * (W // P)
    seq_lat = 2 * seq_per
    text_seq = 512
    in_channels = model.config.in_channels

    print(f"  latent_seq={seq_lat} (noisy+cond)  text_seq={text_seq}  in_channels={in_channels}", flush=True)

    hidden_states = torch.randn(1, seq_lat, in_channels, device=DEVICE, dtype=DTYPE)
    encoder_hidden_states = torch.randn(1, text_seq, 3584, device=DEVICE, dtype=DTYPE)
    encoder_hidden_states_mask = torch.ones(1, text_seq, dtype=torch.long, device=DEVICE)
    timestep = torch.tensor([1.0], device=DEVICE, dtype=DTYPE)
    img_shapes = [[(1, H // P, W // P), (1, H // P, W // P)]]
    txt_seq_lens = [text_seq]

    def fwd():
        with torch.no_grad():
            return model(
                hidden_states=hidden_states,
                encoder_hidden_states=encoder_hidden_states,
                encoder_hidden_states_mask=encoder_hidden_states_mask,
                timestep=timestep,
                img_shapes=img_shapes,
                txt_seq_lens=txt_seq_lens,
                return_dict=False,
            )

    flops = count_flops(fwd)
    flops_t = flops / 1e12
    print(f"  Per-step FLOPs = {flops:,}  ({flops_t:.4f} TFLOPs)", flush=True)
    print(f"  Total at 50 steps  = {flops_t * 50:.2f} TFLOPs", flush=True)

    del model, hidden_states, encoder_hidden_states
    free()
    return flops_t


# ─────────────────────────────────────────────────────────────────────────
# 3. VLM forward pass (Qwen3-VL-30B-A3B MoE)
# ─────────────────────────────────────────────────────────────────────────
def profile_vlm():
    print("\n=== Profiling Qwen3-VL-30B-A3B-Instruct (VLM) ===", flush=True)
    from transformers import AutoModelForImageTextToText, AutoConfig

    print("Loading VLM (30B MoE; needs lots of GPU memory)...", flush=True)
    # Use eager attention to avoid SDPA/GQA shape mismatch in FlopCounterMode
    model = AutoModelForImageTextToText.from_pretrained(
        "Qwen/Qwen3-VL-30B-A3B-Instruct",
        torch_dtype=DTYPE,
        device_map={"": 0},
        low_cpu_mem_usage=True,
        attn_implementation="eager",
    ).eval()

    results = {}

    # Verify call: ~294 prompt tokens (image + question), ~23 decoded
    # Feedback call: ~316 prompt tokens (image + question), ~55 decoded
    for label, seq_in, seq_out in [
        ("verify", 294, 23),
        ("feedback", 316, 55),
    ]:
        # Prefill
        input_ids = torch.randint(0, 100000, (1, seq_in), device=DEVICE)
        attention_mask = torch.ones(1, seq_in, device=DEVICE, dtype=torch.long)

        def prefill_fwd():
            with torch.no_grad():
                return model(input_ids=input_ids, attention_mask=attention_mask, use_cache=False)

        flops_prefill = count_flops(prefill_fwd)
        flops_prefill_t = flops_prefill / 1e12

        # Decode 1 token (with KV cache); approximate decode_per_token cost
        # We use cache_position trick: single token forward
        decode_input = torch.randint(0, 100000, (1, 1), device=DEVICE)
        decode_mask = torch.ones(1, seq_in + 1, device=DEVICE, dtype=torch.long)
        # Use prefill + 1-token call separately is complex. Approximate:
        # decode_flops_per_token ≈ prefill_flops / seq_in (fair for KV-cached MoE).

        # More precise: do a 2-token forward, take the difference. Cheaper: just use
        # the prefill_per_token rate × seq_out as a lower bound (ignores KV-cache lookup overhead).
        flops_decode_per_tok = flops_prefill_t / seq_in
        flops_decode_total = flops_decode_per_tok * seq_out
        flops_total_call = flops_prefill_t + flops_decode_total

        print(f"  [{label}] prefill (seq={seq_in}): {flops_prefill_t:.4f} TFLOPs"
              f"  decode×{seq_out}: {flops_decode_total:.4f} TFLOPs"
              f"  total: {flops_total_call:.4f} TFLOPs", flush=True)
        results[label] = {
            "prefill_tflops": flops_prefill_t,
            "decode_tflops": flops_decode_total,
            "total_tflops": flops_total_call,
        }

    del model
    free()
    return results


def main():
    out = {}

    try:
        out["t2i_per_step_tflops"] = profile_t2i()
    except Exception as e:
        print(f"T2I failed: {e}", flush=True)
        import traceback; traceback.print_exc()
        out["t2i_per_step_tflops"] = None

    try:
        out["i2i_per_step_tflops"] = profile_i2i()
    except Exception as e:
        print(f"I2I failed: {e}", flush=True)
        import traceback; traceback.print_exc()
        out["i2i_per_step_tflops"] = None

    try:
        out["vlm"] = profile_vlm()
    except Exception as e:
        print(f"VLM failed: {e}", flush=True)
        import traceback; traceback.print_exc()
        out["vlm"] = None

    print("\n=== SUMMARY ===")
    print(json.dumps(out, indent=2, default=str))

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "measured_flops.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"\nSaved to {out_path}", flush=True)


if __name__ == "__main__":
    main()
