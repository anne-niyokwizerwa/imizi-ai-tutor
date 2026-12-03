"""OpenAI-compatible REST API provider adapter (OpenAI, Groq, OpenRouter, Together)."""
import json
import os
import time
import urllib.error
import urllib.request

from .base import (
    AIProviderError,
    AIProviderNotConfiguredError,
    AIProviderResult,
    BaseAIProvider,
    extract_json_object,
)


class OpenAICompatibleProvider(BaseAIProvider):
    """Adapter for OpenAI-compatible chat completions and embeddings APIs."""

    provider_name = "openai"

    def __init__(
        self,
        model_name: str = "gpt-4o-mini",
        embedding_model: str = "text-embedding-3-small",
        base_url: str | None = None,
    ):
        super().__init__(model_name=model_name, embedding_model=embedding_model)
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.base_url = (
            base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        ).rstrip("/")

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def configuration_hint(self) -> str:
        return "Set OPENAI_API_KEY (and optional OPENAI_BASE_URL) in your .env file."

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> AIProviderResult:
        if not self.is_configured():
            raise AIProviderNotConfiguredError(self.configuration_hint())

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model_name,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        started = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise AIProviderError(f"OpenAI-compatible API HTTP {exc.code}: {detail[:300]}") from exc
        except Exception as exc:
            raise AIProviderError(f"OpenAI-compatible request failed: {exc}") from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        choices = body.get("choices") or []
        if not choices:
            raise AIProviderError("Provider returned no completion choices.")
        raw_text = choices[0].get("message", {}).get("content", "")
        parsed = extract_json_object(raw_text)

        usage_raw = body.get("usage") or {}
        usage = {
            "prompt_tokens": int(usage_raw.get("prompt_tokens", 0)),
            "completion_tokens": int(usage_raw.get("completion_tokens", 0)),
        }
        return AIProviderResult(
            parsed_json=parsed,
            raw_text=raw_text,
            provider=self.provider_name,
            model=self.model_name,
            latency_ms=latency_ms,
            usage=usage,
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]] | None:
        if not self.is_configured() or not texts:
            return None
        url = f"{self.base_url}/embeddings"
        payload = {"model": self.embedding_model, "input": texts}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return [item["embedding"] for item in body.get("data", [])]
        except Exception:
            return None
