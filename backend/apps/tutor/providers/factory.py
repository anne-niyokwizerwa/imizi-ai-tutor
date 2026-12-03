"""Factory for selecting and inspecting configurable AI providers."""
import os

from .base import AIProviderError, BaseAIProvider
from .gemini_provider import GeminiProvider
from .ollama_provider import OllamaProvider
from .openai_provider import OpenAICompatibleProvider


def get_ai_provider(
    provider_override: str | None = None,
    model_override: str | None = None,
) -> BaseAIProvider:
    """Instantiate the configured AI provider from overrides or environment settings."""
    provider_name = (provider_override or os.getenv("AI_PROVIDER", "gemini")).strip().lower()

    if provider_name == "gemini":
        model = model_override or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        embed = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
        return GeminiProvider(model_name=model, embedding_model=embed)

    if provider_name in ("openai", "openai_compatible"):
        model = model_override or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        embed = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
        return OpenAICompatibleProvider(model_name=model, embedding_model=embed)

    if provider_name == "ollama":
        model = model_override or os.getenv("OLLAMA_MODEL", "qwen2.5:7b-instruct")
        embed = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
        return OllamaProvider(model_name=model, embedding_model=embed)

    raise AIProviderError(
        f"Unsupported AI_PROVIDER '{provider_name}'. Choose one of: gemini, openai, ollama."
    )


def get_providers_status() -> dict:
    """Return safe, secret-free configuration status for all supported providers."""
    active_name = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    gemini = GeminiProvider(model_name=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    openai_p = OpenAICompatibleProvider(model_name=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    ollama = OllamaProvider(model_name=os.getenv("OLLAMA_MODEL", "qwen2.5:7b-instruct"))

    providers = {
        "gemini": {
            "model": gemini.model_name,
            "configured": gemini.is_configured(),
            "type": "cloud",
        },
        "openai": {
            "model": openai_p.model_name,
            "configured": openai_p.is_configured(),
            "type": "cloud_or_compatible",
        },
        "ollama": {
            "model": ollama.model_name,
            "configured": ollama.is_configured(),
            "type": "local_open_source",
        },
    }
    active_info = providers.get(active_name, providers["gemini"])
    return {
        "active_provider": active_name,
        "active_model": active_info["model"],
        "active_configured": active_info["configured"],
        "providers": providers,
    }
