#!/usr/bin/env python
import argparse
import os
import random
import sys
import time
import traceback
from pathlib import Path

from flask import Flask, jsonify, request
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from utils import normalize_image
except Exception:
    normalize_image = None

app = Flask(__name__)
pipe = None
server_args = None
torch = None


def parse_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).lower() in {"1", "true", "yes", "y", "on"}


def get_config(payload):
    if not isinstance(payload, dict):
        return {}
    config = payload.get("config", payload)
    return config if isinstance(config, dict) else {}


def coerce_int(config, names, default):
    for name in names:
        if name in config and config[name] is not None:
            return int(config[name])
    return default


def coerce_float(config, names, default):
    for name in names:
        if name in config and config[name] is not None:
            return float(config[name])
    return default


def coerce_optional_float(config, names):
    for name in names:
        if name in config and config[name] is not None:
            return float(config[name])
    return None


def parse_size(config, default_width, default_height):
    size = config.get("size")
    if isinstance(size, str) and "x" in size:
        width, height = size.lower().split("x", 1)
        return int(width), int(height)
    width = config.get("width", default_width)
    height = config.get("height", default_height)
    return None if width is None else int(width), None if height is None else int(height)


def resolve_dtype(dtype_name):
    if dtype_name == "float16":
        return torch.float16
    if dtype_name == "float32":
        return torch.float32
    return torch.bfloat16


def load_model():
    global pipe, torch
    import torch as torch_module
    from diffusers import QwenImageEditPipeline

    torch = torch_module
    dtype = resolve_dtype(server_args.dtype)
    print(
        f"Loading {server_args.model_name} for I2I edit with dtype={server_args.dtype}, "
        f"device_map={server_args.device_map}, CUDA_VISIBLE_DEVICES={os.environ.get('CUDA_VISIBLE_DEVICES')}",
        flush=True,
    )
    pipe = QwenImageEditPipeline.from_pretrained(
        server_args.model_name,
        torch_dtype=dtype,
        device_map=None if server_args.device_map == "none" else server_args.device_map,
    )
    if server_args.device_map == "none":
        pipe = pipe.to("cuda" if torch.cuda.is_available() else "cpu")
    if server_args.vae_slicing and hasattr(pipe, "enable_vae_slicing"):
        pipe.enable_vae_slicing()
    if server_args.vae_tiling and hasattr(pipe, "enable_vae_tiling"):
        pipe.enable_vae_tiling()
    if server_args.compile_transformer and hasattr(pipe, "transformer"):
        pipe.transformer = torch.compile(pipe.transformer)
    print("I2I edit model loaded successfully", flush=True)


@app.route("/health", methods=["GET"])
def health():
    return jsonify(
        {
            "status": "healthy" if pipe is not None else "loading",
            "model_loaded": pipe is not None,
            "model_name": server_args.model_name if server_args else None,
            "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        }
    )


@app.route("/generate", methods=["POST"])
def generate():
    if pipe is None:
        return jsonify({"success": False, "error": "model is not loaded"}), 503
    started = time.time()
    try:
        config = get_config(request.get_json(force=True, silent=False))
        prompt = config.get("edit_prompt") or config.get("prompt") or ""
        if not prompt:
            return jsonify({"success": False, "error": "missing config.edit_prompt or config.prompt"}), 400

        prev_image_path = config.get("prev_image_path") or config.get("image_path")
        if not prev_image_path:
            return jsonify({"success": False, "error": "missing config.prev_image_path"}), 400

        width, height = parse_size(config, server_args.default_width, server_args.default_height)
        num_inference_steps = coerce_int(
            config,
            ["num_edit_inference_steps", "num_inference_steps", "denoising_steps", "steps"],
            server_args.default_steps,
        )
        true_cfg_scale = coerce_float(
            config,
            ["edit_guidance_scale", "true_cfg_scale", "cfg_scale"],
            server_args.default_true_cfg_scale,
        )
        guidance_scale = coerce_optional_float(config, ["guidance_scale"])
        seed = config.get("seed", server_args.default_seed)
        if seed is None:
            seed = random.randint(0, 2**31 - 1)
        seed = int(seed)

        output_path = Path(config.get("image_save_path", server_args.default_output))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        negative_prompt = config.get("negative_prompt", server_args.default_negative_prompt)
        max_sequence_length = coerce_int(
            config,
            ["max_sequence_length"],
            server_args.default_max_sequence_length,
        )

        prev_image = Image.open(prev_image_path).convert("RGB")
        generator_device = "cuda" if torch.cuda.is_available() else "cpu"
        generator = torch.Generator(device=generator_device).manual_seed(seed)
        kwargs = {
            "image": prev_image,
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "num_inference_steps": num_inference_steps,
            "true_cfg_scale": true_cfg_scale,
            "generator": generator,
            "max_sequence_length": max_sequence_length,
        }
        if width is not None:
            kwargs["width"] = width
        if height is not None:
            kwargs["height"] = height
        if guidance_scale is not None:
            kwargs["guidance_scale"] = guidance_scale

        with torch.inference_mode():
            image = pipe(**kwargs).images[0]
        if parse_bool(config.get("extra_normalization"), False):
            if normalize_image is None:
                raise RuntimeError("extra_normalization requested but utils.normalize_image is unavailable")
            image = normalize_image(image)
        image.save(output_path)
        return jsonify(
            {
                "success": True,
                "output": str(output_path),
                "seed": seed,
                "num_inference_steps": num_inference_steps,
                "true_cfg_scale": true_cfg_scale,
                "elapsed_sec": round(time.time() - started, 3),
            }
        )
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(exc)}), 500


def build_parser():
    parser = argparse.ArgumentParser(description="Serve Qwen-Image-Edit image-to-image generation")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5009)
    parser.add_argument("--cuda-visible-devices", default="1")
    parser.add_argument("--model-name", default="Qwen/Qwen-Image-Edit-2511")
    parser.add_argument("--device-map", default="auto", choices=["auto", "balanced", "balanced_low_0", "sequential", "none"])
    parser.add_argument("--dtype", default="bfloat16", choices=["bfloat16", "float16", "float32"])
    parser.add_argument("--default-width", type=int, default=None)
    parser.add_argument("--default-height", type=int, default=None)
    parser.add_argument("--default-steps", type=int, default=50)
    parser.add_argument("--default-true-cfg-scale", type=float, default=5.0)
    parser.add_argument("--default-negative-prompt", default="")
    parser.add_argument("--default-seed", type=int, default=42)
    parser.add_argument("--default-output", default="./output/qwen_i2i_output.png")
    parser.add_argument("--default-max-sequence-length", type=int, default=512)
    parser.add_argument("--no-vae-slicing", dest="vae_slicing", action="store_false")
    parser.add_argument("--no-vae-tiling", dest="vae_tiling", action="store_false")
    parser.add_argument("--compile-transformer", action="store_true")
    parser.set_defaults(vae_slicing=True, vae_tiling=True)
    return parser


if __name__ == "__main__":
    server_args = build_parser().parse_args()
    os.environ["CUDA_VISIBLE_DEVICES"] = str(server_args.cuda_visible_devices)
    os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "1")
    load_model()
    app.run(host=server_args.host, port=server_args.port, debug=False, threaded=False)
