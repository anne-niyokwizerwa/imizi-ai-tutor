"""Google Gemini REST API provider adapter (recommended for Math + Kinyarwanda)."""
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


class GeminiProvider(BaseAIProvider):
    """Adapter for Google Gemini via the Generative Language REST API."""

    provider_name = "gemini"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-flash-latest")

    def __init__(
        self,
        model_name: str = "gemini-3.5-flash-lite",
        embedding_model: str = "gemini-embedding-001",
    ):
        super().__init__(model_name=model_name, embedding_model=embedding_model)
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def configuration_hint(self) -> str:
        return "Set GEMINI_API_KEY in your .env file (with AI_PROVIDER=gemini)."

    def _call_generate(self, model_name: str, payload: dict) -> dict:
        url = f"{self.BASE_URL}/models/{model_name}:generateContent?key={self.api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> AIProviderResult:
        if not self.is_configured():
            raise AIProviderNotConfiguredError(self.configuration_hint())

        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }

        candidate_models = [self.model_name] + [
            m for m in self.FALLBACK_MODELS if m != self.model_name
        ]
        started = time.perf_counter()
        body = None
        used_model = self.model_name
        last_exc: Exception | None = None

        for model_candidate in candidate_models:
            try:
                body = self._call_generate(model_candidate, payload)
                used_model = model_candidate
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="ignore")
                last_exc = AIProviderError(f"Gemini API HTTP {exc.code}: {detail[:300]}")
                # Retry next fallback only on deprecated/unavailable model errors
                if exc.code in (404, 503):
                    continue
                raise last_exc from exc
            except Exception as exc:
                raise AIProviderError(f"Gemini API request failed: {exc}") from exc

        if body is None:
            raise (last_exc or AIProviderError("Gemini API request failed."))

        latency_ms = int((time.perf_counter() - started) * 1000)
        candidates = body.get("candidates") or []
        if not candidates:
            raise AIProviderError("Gemini returned no response candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = "".join(part.get("text", "") for part in parts)
        parsed = extract_json_object(raw_text)

        usage_meta = body.get("usageMetadata") or {}
        usage = {
            "prompt_tokens": int(usage_meta.get("promptTokenCount", 0)),
            "completion_tokens": int(usage_meta.get("candidatesTokenCount", 0)),
        }
        return AIProviderResult(
            parsed_json=parsed,
            raw_text=raw_text,
            provider=self.provider_name,
            model=used_model,
            latency_ms=latency_ms,
            usage=usage,
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]] | None:
        if not self.is_configured() or not texts:
            return None
        url = f"{self.BASE_URL}/models/{self.embedding_model}:batchEmbedContents?key={self.api_key}"
        payload = {
            "requests": [
                {
                    "model": f"models/{self.embedding_model}",
                    "content": {"parts": [{"text": text[:6000]}]},
                    "outputDimensionality": 768,
                }
                for text in texts
            ]
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                embeddings = data.get("embeddings") or []
                if len(embeddings) != len(texts):
                    return None
                return [item["values"] for item in embeddings]
            except urllib.error.HTTPError as exc:
                if exc.code in (429, 503) and attempt < 3:
                    time.sleep(15 * (attempt + 1))
                    continue
                return None
            except Exception:
                return None
        return None
