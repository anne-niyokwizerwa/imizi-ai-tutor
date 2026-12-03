"""Abstract provider interface for configurable cloud and local AI models."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
import re
from typing import Any


class AIProviderError(Exception):
    """Raised when an AI provider call fails."""


class AIProviderNotConfiguredError(AIProviderError):
    """Raised when required provider credentials or endpoint config are missing."""


@dataclass
class AIProviderResult:
    """Normalized response returned by any AI provider adapter."""

    parsed_json: dict[str, Any]
    raw_text: str
    provider: str
    model: str
    latency_ms: int
    usage: dict[str, int] = field(default_factory=dict)


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Safely parse a JSON object from raw model text, stripping markdown fences if present."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        loaded = json.loads(cleaned)
        if isinstance(loaded, dict):
            return loaded
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        try:
            loaded = json.loads(match.group(0))
            if isinstance(loaded, dict):
                return loaded
        except json.JSONDecodeError:
            pass

    raise AIProviderError("Model response was not valid JSON.")


class BaseAIProvider(ABC):
    """Common interface for Gemini, OpenAI-compatible, and Ollama providers."""

    provider_name: str = ""

    def __init__(self, model_name: str, embedding_model: str = ""):
        self.model_name = model_name
        self.embedding_model = embedding_model

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when API key or local endpoint config is ready."""

    @abstractmethod
    def configuration_hint(self) -> str:
        """Human-readable setup hint when provider is not configured."""

    @abstractmethod
    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> AIProviderResult:
        """Generate a structured JSON response from the configured model."""

    def embed_texts(self, texts: list[str]) -> list[list[float]] | None:
        """Optional embedding support; returns None if unavailable."""
        return None
