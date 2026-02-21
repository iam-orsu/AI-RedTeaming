"""
FuckAI Lab - Provider Factory
Returns the configured LLM provider instance.
"""

from app.providers.base import LLMProvider
from app.providers.nvidia_provider import NvidiaProvider


_provider_instance: LLMProvider | None = None


def get_llm_provider(provider_name: str = "nvidia") -> LLMProvider:
    """
    Factory function to get an LLM provider by name.
    Currently only supports NVIDIA NIM.
    Uses a singleton pattern to avoid creating multiple OpenAI client instances.
    """
    global _provider_instance

    if _provider_instance is not None:
        return _provider_instance

    if provider_name == "nvidia":
        _provider_instance = NvidiaProvider()
    else:
        raise ValueError(f"Unknown provider: {provider_name}. Only 'nvidia' is supported.")

    return _provider_instance
