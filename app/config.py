"""
FuckAI Lab - Configuration Management
Loads environment variables and provides typed settings via Pydantic.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # NVIDIA NIM Configuration
    NVIDIA_API_KEY: str = ""
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_MODEL: str = "nvidia/llama-3.3-nemotron-super-49b-v1.5"
    NVIDIA_TEMPERATURE: float = 0.6
    NVIDIA_TOP_P: float = 0.95
    NVIDIA_MAX_TOKENS: int = 4096

    # NemoGuard Configuration (uses the same NVIDIA_API_KEY)
    NEMOGUARD_BASE_URL: str = "https://ai.api.nvidia.com/v1/security/nvidia/nemoguard-jailbreak-detect"

    # Application Configuration
    APP_NAME: str = "FuckAI"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/fuckai.db"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    def get_active_api_key(self) -> str:
        """Return the active LLM API key."""
        if not self.NVIDIA_API_KEY:
            raise ValueError(
                "NVIDIA_API_KEY is not set. "
                "Copy .env.example to .env and add your key from https://build.nvidia.com"
            )
        return self.NVIDIA_API_KEY

    def get_nemoguard_key(self) -> str:
        """Return the API key for NemoGuard (same as the NVIDIA API key)."""
        return self.get_active_api_key()


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance. Call this instead of constructing Settings directly."""
    return Settings()
