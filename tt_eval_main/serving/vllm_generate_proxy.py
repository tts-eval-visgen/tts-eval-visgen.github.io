#!/usr/bin/env python
import argparse
import base64
import os
import random
import time
import traceback
from pathlib import Path

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
args = None


def config_from_payload(payload):
    if not isinstance(payload, dict):
        return {}
    config = payload.get("config", payload)
    return config if isinstance(config, dict) else {}


def get_int(config, keys, default):
    for key in keys:
        if key in config and config[key] is not None:
            return int(config[key])
    return default


def get_float(config, keys, default=None):
    for key in keys:
        if key in config and config[key] is not None:
            return float(config[key])
    return default


def image_size(config, default_size):
    if isinstance(config.get("size"), str):
        return config["size"]
    width = config.get("width")
    height = config.get("height")
    if width is not None and height is not None:
        return f"{int(width)}x{int(height)}"
    return default_size


def write_b64_response(response, output_path):
    response.raise_for_status()
    payload = response.json()
    image_b64 = payload["data"][0]["b64_json"]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(base64.b64decode(image_b64))


@app.route("/health", methods=["GET"])
def health():
    try:
        response = requests.get(f"{args.vllm_base_url}/health", timeout=2)
        healthy = response.status_code < 500
    except Exception:
        healthy = False
    return jsonify(
        {
            "status": "healthy" if healthy else "unhealthy",
            "mode": args.mode,
            "model": args.model,
            "vllm_base_url": args.vllm_base_url,
        }
    )


@app.route("/generate", methods=["POST"])
def generate():
    started = time.time()
    try:
        config = config_from_payload(request.get_json(force=True, silent=False))
        output_path = Path(config.get("image_save_path", args.default_output))
        steps = get_int(config, ["num_edit_inference_steps", "num_inference_steps", "denoising_steps", "steps"], args.default_steps)
        seed = config.get("seed", args.default_seed)
        if seed is None:
            seed = random.randint(0, 2**31 - 1)
        seed = int(seed)
        size = image_size(config, args.default_size)

        if args.mode == "t2i":
            prompt = config.get("prompt", "")
            if not prompt:
                return jsonify({"success": False, "error": "missing config.prompt"}), 400
            body = {
                "model": args.model,
                "prompt": prompt,
                "size": size,
                "n": int(config.get("n", 1)),
                "response_format": "b64_json",
                "num_inference_steps": steps,
                "seed": seed,
            }
            for local_key, remote_key in [
                ("negative_prompt", "negative_prompt"),
                ("guidance_scale", "guidance_scale"),
                ("true_cfg_scale", "true_cfg_scale"),
                ("cfg_scale", "true_cfg_scale"),
            ]:
                value = config.get(local_key)
                if value is not None:
                    body[remote_key] = value
            response = requests.post(f"{args.vllm_base_url}/v1/images/generations", json=body, timeout=args.timeout)
        else:
            prompt = config.get("edit_prompt") or config.get("prompt") or ""
            prev_image_path = config.get("prev_image_path") or config.get("image_path")
            if not prompt:
                return jsonify({"success": False, "error": "missing config.edit_prompt or config.prompt"}), 400
            if not prev_image_path:
                return jsonify({"success": False, "error": "missing config.prev_image_path"}), 400

            form = {
                "model": args.model,
                "prompt": prompt,
                "size": size,
                "n": str(int(config.get("n", 1))),
                "response_format": "b64_json",
                "output_format": config.get("output_format", "png"),
                "num_inference_steps": str(steps),
                "seed": str(seed),
            }
            true_cfg_scale = get_float(config, ["edit_guidance_scale", "true_cfg_scale", "cfg_scale"])
            if true_cfg_scale is not None:
                form["true_cfg_scale"] = str(true_cfg_scale)
            guidance_scale = get_float(config, ["guidance_scale"])
            if guidance_scale is not None:
                form["guidance_scale"] = str(guidance_scale)
            if config.get("negative_prompt") is not None:
                form["negative_prompt"] = config["negative_prompt"]

            with open(prev_image_path, "rb") as image_file:
                files = {"image": (os.path.basename(prev_image_path), image_file)}
                response = requests.post(
                    f"{args.vllm_base_url}/v1/images/edits",
                    data=form,
                    files=files,
                    timeout=args.timeout,
                )

        write_b64_response(response, output_path)
        return jsonify(
            {
                "success": True,
                "output": str(output_path),
                "seed": seed,
                "num_inference_steps": steps,
                "elapsed_sec": round(time.time() - started, 3),
            }
        )
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(exc)}), 500


def parse_args():
    parser = argparse.ArgumentParser(description="Compatibility /generate proxy for vLLM-Omni image servers")
    parser.add_argument("--mode", choices=["t2i", "i2i"], required=True)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--vllm-base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--default-size", default="512x512")
    parser.add_argument("--default-steps", type=int, default=50)
    parser.add_argument("--default-seed", type=int, default=42)
    parser.add_argument("--default-output", default="./output/qwen_vllm_proxy_output.png")
    parser.add_argument("--timeout", type=int, default=3600)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    app.run(host=args.host, port=args.port, debug=False, threaded=False)
