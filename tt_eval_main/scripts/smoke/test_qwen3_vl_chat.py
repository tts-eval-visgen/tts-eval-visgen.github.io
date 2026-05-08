#!/usr/bin/env python
import argparse
import json

import requests


def build_messages(prompt, image_url):
    content = []
    if image_url:
        content.append({"type": "image_url", "image_url": {"url": image_url}})
    content.append({"type": "text", "text": prompt})
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": content},
    ]


def main():
    parser = argparse.ArgumentParser(description="Smoke test a running Qwen3-VL vLLM OpenAI-compatible server.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8010/v1")
    parser.add_argument("--model", default="Qwen/Qwen3-VL-30B-A3B-Instruct")
    parser.add_argument("--prompt", default="Reply with exactly: qwen3-vl server ok")
    parser.add_argument("--image-url", default=None)
    parser.add_argument("--max-tokens", type=int, default=32)
    parser.add_argument("--timeout", type=int, default=3600)
    args = parser.parse_args()

    response = requests.post(
        f"{args.base_url.rstrip('/')}/chat/completions",
        json={
            "model": args.model,
            "messages": build_messages(args.prompt, args.image_url),
            "max_tokens": args.max_tokens,
            "temperature": 0,
        },
        timeout=args.timeout,
    )
    response.raise_for_status()
    payload = response.json()
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
