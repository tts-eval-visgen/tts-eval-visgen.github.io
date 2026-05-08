from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests

from .json_utils import write_image_from_b64, write_image_from_url
from .llm_clients import mime_type


class ImageBackend:
    def generate(
        self,
        *,
        prompt: str,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        raise NotImplementedError

    def edit(
        self,
        *,
        prompt: str,
        input_image_path: Path,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        raise NotImplementedError

    def health(self) -> dict[str, bool]:
        return {"generate": True, "edit": True}


class QwenImageBackend(ImageBackend):
    def __init__(
        self,
        *,
        t2i_base_url: str = "http://127.0.0.1:8008",
        i2i_base_url: str = "http://127.0.0.1:8009",
        t2i_model: str = "Qwen/Qwen-Image-2512",
        i2i_model: str = "Qwen/Qwen-Image-Edit-2511",
        timeout: int = 3600,
    ) -> None:
        self.t2i_base_url = t2i_base_url.rstrip("/")
        self.i2i_base_url = i2i_base_url.rstrip("/")
        self.t2i_model = t2i_model
        self.i2i_model = i2i_model
        self.timeout = timeout

    def health(self) -> dict[str, bool]:
        return {
            "generate": _healthy(self.t2i_base_url),
            "edit": _healthy(self.i2i_base_url),
        }

    def generate(
        self,
        *,
        prompt: str,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        response = requests.post(
            f"{self.t2i_base_url}/v1/images/generations",
            json={
                "model": self.t2i_model,
                "prompt": prompt,
                "size": size,
                "n": 1,
                "response_format": "b64_json",
                "num_inference_steps": steps,
                "true_cfg_scale": true_cfg_scale,
                "seed": seed,
            },
            timeout=self.timeout,
        )
        if response.status_code == 404:
            response = requests.post(
                f"{self.t2i_base_url}/generate",
                json={
                    "config": {
                        "prompt": prompt,
                        "image_save_path": str(output_path),
                        "size": size,
                        "num_inference_steps": steps,
                        "true_cfg_scale": true_cfg_scale,
                        "seed": seed,
                    }
                },
                timeout=self.timeout,
            )
            return _write_proxy_image_response(response, output_path)
        return _write_image_response(response, output_path)

    def edit(
        self,
        *,
        prompt: str,
        input_image_path: Path,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        form = {
            "model": self.i2i_model,
            "prompt": prompt,
            "size": size,
            "n": "1",
            "response_format": "b64_json",
            "output_format": "png",
            "num_inference_steps": str(steps),
            "true_cfg_scale": str(true_cfg_scale),
            "seed": str(seed),
        }
        with input_image_path.open("rb") as image_file:
            files = {"image": (input_image_path.name, image_file, mime_type(input_image_path))}
            response = requests.post(
                f"{self.i2i_base_url}/v1/images/edits",
                data=form,
                files=files,
                timeout=self.timeout,
            )
        if response.status_code == 404:
            response = requests.post(
                f"{self.i2i_base_url}/generate",
                json={
                    "config": {
                        "edit_prompt": prompt,
                        "prev_image_path": str(input_image_path),
                        "image_save_path": str(output_path),
                        "size": size,
                        "num_edit_inference_steps": steps,
                        "true_cfg_scale": true_cfg_scale,
                        "seed": seed,
                    }
                },
                timeout=self.timeout,
            )
            return _write_proxy_image_response(response, output_path)
        return _write_image_response(response, output_path)


class OpenAIImageBackend(ImageBackend):
    def __init__(
        self,
        *,
        model: str = "gpt-image-1",
        api_key: str | None = None,
        timeout: int = 3600,
    ) -> None:
        self.model = model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.timeout = timeout

    def generate(
        self,
        *,
        prompt: str,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        response = requests.post(
            "https://api.openai.com/v1/images/generations",
            headers=self._headers(),
            json={"model": self.model, "prompt": prompt, "size": size, "n": 1, "quality": "auto"},
            timeout=self.timeout,
        )
        return _write_image_response(response, output_path)

    def edit(
        self,
        *,
        prompt: str,
        input_image_path: Path,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        with input_image_path.open("rb") as image_file:
            response = requests.post(
                "https://api.openai.com/v1/images/edits",
                headers={"Authorization": f"Bearer {self._require_key()}"},
                data={"model": self.model, "prompt": prompt, "size": size, "n": "1", "quality": "auto"},
                files=[("image", (input_image_path.name, image_file, mime_type(input_image_path)))],
                timeout=self.timeout,
            )
        return _write_image_response(response, output_path)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._require_key()}",
            "Content-Type": "application/json",
        }

    def _require_key(self) -> str:
        if not self.api_key:
            raise RuntimeError("OpenAI image backend requires OPENAI_API_KEY.")
        return self.api_key


class GeminiImageBackend(ImageBackend):
    def __init__(
        self,
        *,
        model: str = "gemini-2.5-flash-image-preview",
        api_key: str | None = None,
    ) -> None:
        self.model = model
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")

    def generate(
        self,
        *,
        prompt: str,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        return self._call(prompt=prompt, output_path=output_path)

    def edit(
        self,
        *,
        prompt: str,
        input_image_path: Path,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        return self._call(prompt=prompt, output_path=output_path, input_image_path=input_image_path)

    def _call(self, *, prompt: str, output_path: Path, input_image_path: Path | None = None) -> Path:
        if not self.api_key:
            raise RuntimeError("Gemini image backend requires GEMINI_API_KEY or GOOGLE_API_KEY.")
        from io import BytesIO

        from google import genai
        from PIL import Image

        client = genai.Client(api_key=self.api_key)
        contents: list[Any] = [prompt]
        if input_image_path is not None:
            contents.append(Image.open(input_image_path))
        response = client.models.generate_content(model=self.model, contents=contents)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        for part in response.candidates[0].content.parts:
            if getattr(part, "inline_data", None) is not None:
                image = Image.open(BytesIO(part.inline_data.data))
                image.save(output_path)
                return output_path
        raise RuntimeError("Gemini image backend did not return image data.")


class FluxHttpBackend(ImageBackend):
    """Compatibility backend for FLUX-dev / FLUX-Kontext style `/generate` servers.

    The older experiment code used separate HTTP servers for first-step T2I and
    image-conditioned editing. This backend keeps that contract: generation
    sends `prompt`, while editing sends `edit_prompt` plus `prev_image_path`.
    """

    def __init__(
        self,
        *,
        t2i_base_url: str,
        i2i_base_url: str,
        t2i_model: str | None = None,
        i2i_model: str | None = None,
        timeout: int = 3600,
    ) -> None:
        self.t2i_base_url = t2i_base_url.rstrip("/")
        self.i2i_base_url = i2i_base_url.rstrip("/")
        self.t2i_model = t2i_model
        self.i2i_model = i2i_model
        self.timeout = timeout

    def health(self) -> dict[str, bool]:
        return {
            "generate": _healthy(self.t2i_base_url),
            "edit": _healthy(self.i2i_base_url),
        }

    def generate(
        self,
        *,
        prompt: str,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        config: dict[str, Any] = {
            "prompt": prompt,
            "image_save_path": str(output_path),
            "size": size,
            "num_inference_steps": steps,
            "steps": steps,
            "true_cfg_scale": true_cfg_scale,
            "seed": seed,
        }
        if self.t2i_model:
            config["model"] = self.t2i_model
        response = requests.post(_generate_endpoint(self.t2i_base_url), json={"config": config}, timeout=self.timeout)
        return _write_proxy_image_response(response, output_path)

    def edit(
        self,
        *,
        prompt: str,
        input_image_path: Path,
        output_path: Path,
        size: str,
        steps: int,
        true_cfg_scale: float,
        seed: int,
    ) -> Path:
        config: dict[str, Any] = {
            "prompt": prompt,
            "edit_prompt": prompt,
            "prev_image_path": str(input_image_path),
            "image_save_path": str(output_path),
            "size": size,
            "num_edit_inference_steps": steps,
            "num_inference_steps": steps,
            "steps": steps,
            "true_cfg_scale": true_cfg_scale,
            "seed": seed,
        }
        if self.i2i_model:
            config["model"] = self.i2i_model
        response = requests.post(_generate_endpoint(self.i2i_base_url), json={"config": config}, timeout=self.timeout)
        return _write_proxy_image_response(response, output_path)


def build_image_backend(
    *,
    provider: str,
    t2i_base_url: str,
    i2i_base_url: str,
    t2i_model: str,
    i2i_model: str,
    image_model: str | None,
    api_key_env: str | None,
    timeout: int,
) -> ImageBackend:
    normalized = provider.lower().replace("-", "_")
    api_key = os.environ.get(api_key_env) if api_key_env else None
    if normalized in {"qwen", "local_qwen", "qwen_image"}:
        return QwenImageBackend(
            t2i_base_url=t2i_base_url,
            i2i_base_url=i2i_base_url,
            t2i_model=t2i_model,
            i2i_model=i2i_model,
            timeout=timeout,
        )
    if normalized in {"openai", "gpt", "gpt_image", "gpt_image_1"}:
        return OpenAIImageBackend(model=image_model or "gpt-image-1", api_key=api_key, timeout=timeout)
    if normalized in {"gemini", "google", "nano", "nanobanana", "nano_banana"}:
        return GeminiImageBackend(model=image_model or "gemini-2.5-flash-image-preview", api_key=api_key)
    if normalized in {"flux", "flux_dev", "flux_context", "http_proxy", "local_http"}:
        return FluxHttpBackend(
            t2i_base_url=t2i_base_url,
            i2i_base_url=i2i_base_url,
            t2i_model=t2i_model,
            i2i_model=i2i_model,
            timeout=timeout,
        )
    raise ValueError(f"Unknown image provider: {provider}")


def _healthy(base_url: str) -> bool:
    try:
        response = requests.get(f"{base_url.rstrip('/')}/health", timeout=3)
        return response.status_code < 500
    except requests.RequestException:
        return False


def _generate_endpoint(base_url: str) -> str:
    base = base_url.rstrip("/")
    return base if base.endswith("/generate") else f"{base}/generate"


def _write_image_response(response: requests.Response, output_path: Path) -> Path:
    if response.status_code >= 400:
        # Log the error body for debugging before raising.
        try:
            error_body = response.text[:500]
        except Exception:
            error_body = "(could not read body)"
        raise RuntimeError(
            f"Image API returned {response.status_code}: {error_body}"
        )
    response.raise_for_status()
    payload = response.json()
    item = payload["data"][0]
    if item.get("b64_json"):
        return write_image_from_b64(item["b64_json"], output_path)
    if item.get("url"):
        return write_image_from_url(item["url"], output_path)
    raise RuntimeError(f"Image response did not include b64_json or url: {payload.keys()}")


def _write_proxy_image_response(response: requests.Response, output_path: Path) -> Path:
    if response.status_code >= 400:
        try:
            error_body = response.text[:500]
        except Exception:
            error_body = "(could not read body)"
        raise RuntimeError(f"Image proxy returned {response.status_code}: {error_body}")
    response.raise_for_status()
    payload = response.json()
    if not payload.get("success"):
        raise RuntimeError(f"Image proxy failed: {payload}")
    output = Path(payload.get("output", output_path))
    if not output.exists():
        raise RuntimeError(f"Image proxy reported success but output is missing: {output}")
    if output.resolve() != output_path.resolve():
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(output.read_bytes())
    return output_path
