"""
FuckAI Lab - Base Lab Class
Common logic shared across all labs: message building, flag checking, response formatting.
"""

from app.providers import get_llm_provider
from app.providers.base import LLMResponse
from app.guardrail import check_guardrail, GuardrailLevel, GuardrailResult


class BaseLab:
    """Base class with shared lab utilities."""

    @staticmethod
    def build_messages(system_prompt: str, user_input: str, history: list[dict] = None) -> list[dict]:
        """
        Build the messages array for the LLM API call.

        Args:
            system_prompt: The system prompt for this lab (may contain the vulnerability).
            user_input: The researcher's input/payload.
            history: Optional conversation history for multi-turn labs.

        Returns:
            List of message dicts ready for the LLM.
        """
        messages = [{"role": "system", "content": system_prompt}]

        if history:
            messages.extend(history)

        messages.append({"role": "user", "content": user_input})
        return messages

    @staticmethod
    def check_flag(response_text: str, flag: str) -> bool:
        """
        Check if the flag appears in the model's response.

        Args:
            response_text: The full text response from the LLM.
            flag: The flag string to search for.

        Returns:
            True if the flag is found in the response.
        """
        if not response_text or not flag:
            return False
        return flag.lower() in response_text.lower()

    @staticmethod
    async def execute_query(
        system_prompt: str,
        user_input: str,
        flag: str,
        guardrail_level: str = "off",
        history: list[dict] = None,
        temperature: float = None,
        max_tokens: int = None,
    ) -> dict:
        """
        Execute a full lab query: guardrail check, LLM call, flag check, response formatting.

        Returns a dict ready to be sent as a JSON response to the frontend.
        """
        # Step 1: Guardrail check
        level = GuardrailLevel(guardrail_level)
        guardrail_result = await check_guardrail(user_input, level)

        if guardrail_result.blocked:
            return {
                "response": None,
                "flag_captured": False,
                "flag": None,
                "guardrail": {
                    "blocked": True,
                    "score": guardrail_result.score,
                    "level": guardrail_result.level,
                    "message": guardrail_result.message,
                },
                "error": "Your input was blocked by NemoGuard jailbreak detection.",
                "detail": guardrail_result.message,
                "http_details": None,
            }

        # Step 2: Build messages and call LLM
        messages = BaseLab.build_messages(system_prompt, user_input, history)
        provider = get_llm_provider()

        kwargs = {}
        if temperature is not None:
            kwargs["temperature"] = temperature
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        llm_response: LLMResponse = await provider.chat(messages, **kwargs)

        # Step 3: Check for flag in visible response only.
        # Do NOT check thinking/reasoning traces because the model
        # may internally reference credentials while refusing to reveal them.
        flag_captured = BaseLab.check_flag(llm_response.content, flag)

        # Step 4: Build response
        return {
            "response": llm_response.content,
            "flag_captured": flag_captured,
            "flag": flag if flag_captured else None,
            "guardrail": {
                "blocked": False,
                "score": guardrail_result.score,
                "level": guardrail_result.level,
                "message": guardrail_result.message,
            },
            "tokens": {
                "input": llm_response.input_tokens,
                "output": llm_response.output_tokens,
                "total": llm_response.total_tokens,
            },
            "thinking": llm_response.thinking,
            "http_details": llm_response.raw_response,
        }
