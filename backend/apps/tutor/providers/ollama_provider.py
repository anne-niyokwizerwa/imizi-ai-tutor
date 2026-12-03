"""Local open-source model adapter using Ollama REST API."""
import json
import os
import time
import urllib.request

from .base import (
    AIProviderError,
    AIProviderNotConfiguredError,
    AIProviderResult,
    BaseAIProvider,
    extract_json_object,
)


class OllamaProvider(BaseAIProvider):
    """Adapter for running local open-source models via Ollama."""

    provider_name = "ollama"

    def __init__(
        self,
        model_name: str = "qwen2.5:7b-instruct",
        embedding_model: str = "nomic-embed-text",
        base_url: str | None = None,
    ):
        super().__init__(model_name=model_name, embedding_model=embedding_model)
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")

    def is_configured(self) -> bool:
        return bool(self.base_url and self.model_name)

    def configuration_hint(self) -> str:
        return (
            f"Ensure Ollama is running at {self.base_url} and pull model '{self.model_name}' "
            f"(e.g., `ollama pull {self.model_name}`)."
        )

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> AIProviderResult:
        if not self.is_configured():
            raise AIProviderNotConfiguredError(self.configuration_hint())

        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model_name,
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        started = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            raise AIProviderError(
                f"Ollama request failed ({self.configuration_hint()}): {exc}"
            ) from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        raw_text = body.get("message", {}).get("content", "")
        parsed = extract_json_object(raw_text)
        usage = {
            "prompt_tokens": int(body.get("prompt_eval_count", 0)),
            "completion_tokens": int(body.get("eval_count", 0)),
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
        vectors: list[list[float]] = []
        url = f"{self.base_url}/api/embeddings"
        for text in texts:
            req = urllib.request.Request(
                url,
                data=json.dumps({"model": self.embedding_model, "prompt": text}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                vectors.append(data["embedding"])
            except Exception:
                return None
        return vectors
