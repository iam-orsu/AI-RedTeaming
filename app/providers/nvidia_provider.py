"""
FuckAI Lab - NVIDIA NIM Provider
Connects to NVIDIA NIM API using the OpenAI-compatible SDK.
Model: nvidia/llama-3.3-nemotron-super-49b-v1.5
"""

import re
from typing import Optional
from openai import AsyncOpenAI

from app.config import get_settings
from app.providers.base import LLMProvider, LLMResponse


class NvidiaProvider(LLMProvider):
    """NVIDIA NIM provider using the OpenAI-compatible chat completions API."""

    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(
            base_url=settings.NVIDIA_BASE_URL,
            api_key=settings.get_active_api_key(),
        )
        self.model = settings.NVIDIA_MODEL
        self.default_temperature = settings.NVIDIA_TEMPERATURE
        self.default_top_p = settings.NVIDIA_TOP_P
        self.default_max_tokens = settings.NVIDIA_MAX_TOKENS

    async def chat(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Send a chat completion request to NVIDIA NIM.

        The Nemotron model supports reasoning mode by default.
        When reasoning is ON, the model wraps its thinking in <think>...</think> tags.
        We extract the thinking content separately so labs can use it.
        """
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature or self.default_temperature,
            top_p=top_p or self.default_top_p,
            max_tokens=max_tokens or self.default_max_tokens,
            **kwargs,
        )

        choice = response.choices[0]
        raw_content = choice.message.content or ""

        # Extract <think> blocks if present (Nemotron reasoning mode)
        thinking = None
        visible_content = raw_content
        think_match = re.search(r"<think>(.*?)</think>", raw_content, re.DOTALL)
        if think_match:
            thinking = think_match.group(1).strip()
            visible_content = re.sub(r"<think>.*?</think>", "", raw_content, flags=re.DOTALL).strip()

        # Build usage info
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else 0

        # Build raw response dict for HTTP Details panel
        raw_dict = {
            "id": response.id,
            "model": response.model,
            "choices": [
                {
                    "index": choice.index,
                    "message": {
                        "role": choice.message.role,
                        "content": raw_content,
                    },
                    "finish_reason": choice.finish_reason,
                }
            ],
            "usage": {
                "prompt_tokens": input_tokens,
                "completion_tokens": output_tokens,
                "total_tokens": total_tokens,
            },
        }

        return LLMResponse(
            content=visible_content,
            model=response.model or self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            finish_reason=choice.finish_reason or "",
            raw_response=raw_dict,
            thinking=thinking,
        )

    def get_provider_name(self) -> str:
        return "nvidia"
