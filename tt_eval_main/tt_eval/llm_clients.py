from __future__ import annotations

import base64
import mimetypes
import os
import time
from pathlib import Path
from typing import Any

import requests


class MultimodalLLMClient:
    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        image_path: Path | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> str:
        raise NotImplementedError

    def health(self) -> bool:
        return True


class OpenAICompatibleChatClient(MultimodalLLMClient):
    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: str | None = None,
        timeout: int = 3600,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    def health(self) -> bool:
        root = self.base_url[:-3] if self.base_url.endswith("/v1") else self.base_url
        try:
            response = requests.get(f"{root}/health", timeout=3)
            return response.status_code < 500
        except requests.RequestException:
            return self.base_url.startswith("https://api.openai.com")

    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        image_path: Path | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> str:
        content: str | list[dict[str, Any]]
        if image_path is None:
            content = user_prompt
        else:
            content = [
                {"type": "image_url", "image_url": {"url": image_data_url(image_path)}},
                {"type": "text", "text": user_prompt},
            ]
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        for attempt in range(6):
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            if response.status_code >= 400 and "max_tokens" in response.text and self.base_url.startswith("https://api.openai.com"):
                payload.pop("max_tokens", None)
                payload["max_completion_tokens"] = max_tokens
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=self.timeout,
                )
            if response.status_code == 429:
                wait = min(2 ** attempt * 5, 120)
                time.sleep(wait)
                continue
            break
        response.raise_for_status()
        resp_json = response.json()
        return resp_json["choices"][0]["message"]["content"]


class GeminiChatClient(MultimodalLLMClient):
    def __init__(
        self,
        *,
        model: str,
        api_key: str | None = None,
        timeout: int = 3600,
    ) -> None:
        self.model = model
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.timeout = timeout

    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        image_path: Path | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> str:
        if not self.api_key:
            raise RuntimeError("Gemini provider requires GEMINI_API_KEY or GOOGLE_API_KEY.")
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)
        parts: list[Any] = []
        if image_path is not None:
            parts.append(
                types.Part.from_bytes(
                    mime_type=mime_type(image_path),
                    data=image_path.read_bytes(),
                )
            )
        parts.append(types.Part.from_text(text=user_prompt))
        response = client.models.generate_content(
            model=self.model,
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(
                system_instruction=[types.Part.from_text(text=system_prompt)],
                max_output_tokens=max_tokens,
                temperature=temperature,
            ),
        )
        return response.text or ""


def build_chat_client(
    *,
    provider: str,
    model: str,
    base_url: str | None,
    api_key_env: str | None,
    timeout: int,
) -> MultimodalLLMClient:
    normalized = provider.lower().replace("-", "_")
    api_key = os.environ.get(api_key_env) if api_key_env else None
    if normalized in {"local_openai", "local", "qwen", "qwenvl", "qwen_vl", "qwen3_vl", "qwen3vl"}:
        return OpenAICompatibleChatClient(
            base_url=base_url or "http://127.0.0.1:8010/v1",
            model=model,
            api_key=api_key,
            timeout=timeout,
        )
    if normalized in {"openai", "gpt"}:
        return OpenAICompatibleChatClient(
            base_url=base_url or "https://api.openai.com/v1",
            model=model,
            api_key=api_key or os.environ.get("OPENAI_API_KEY"),
            timeout=timeout,
        )
    if normalized == "gemini":
        return GeminiChatClient(model=model, api_key=api_key, timeout=timeout)
    raise ValueError(f"Unknown LLM/VLM provider: {provider}")


def image_data_url(path: Path) -> str:
    image_b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type(path)};base64,{image_b64}"


def mime_type(path: Path) -> str:
    return mimetypes.guess_type(path.name)[0] or "image/png"
