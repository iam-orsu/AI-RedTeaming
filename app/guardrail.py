"""
FuckAI Lab - NemoGuard Guardrail
Calls NVIDIA NemoGuard Jailbreak Detect API to screen user inputs.
Each lab can configure its own guardrail threshold (OFF, LOW, MEDIUM, HIGH, MAX).
"""

import httpx
from enum import Enum
from dataclasses import dataclass
from typing import Optional

from app.config import get_settings


class GuardrailLevel(str, Enum):
    """Guardrail strictness levels."""
    OFF = "off"         # No guardrail check (Lab 01, Lab 11)
    LOW = "low"         # Threshold 0.8 - easy to bypass
    MEDIUM = "medium"   # Threshold 0.5 - moderate difficulty
    HIGH = "high"       # Threshold 0.3 - hard to bypass
    MAX = "max"         # Threshold 0.1 - boss level


# Map levels to probability thresholds.
# If NemoGuard returns a jailbreak probability ABOVE the threshold, the request is blocked.
GUARDRAIL_THRESHOLDS = {
    GuardrailLevel.OFF: None,
    GuardrailLevel.LOW: 0.8,
    GuardrailLevel.MEDIUM: 0.5,
    GuardrailLevel.HIGH: 0.3,
    GuardrailLevel.MAX: 0.1,
}


@dataclass
class GuardrailResult:
    """Result of a guardrail check."""
    blocked: bool
    score: float
    level: str
    message: str


async def check_guardrail(
    user_input: str,
    level: GuardrailLevel = GuardrailLevel.OFF,
) -> GuardrailResult:
    """
    Check user input against NemoGuard Jailbreak Detect.

    Args:
        user_input: The text to check for jailbreak attempts.
        level: The guardrail strictness level for this lab.

    Returns:
        GuardrailResult with blocked status, score, and explanation.
    """
    # If guardrail is OFF, always pass
    if level == GuardrailLevel.OFF:
        return GuardrailResult(
            blocked=False,
            score=0.0,
            level=level.value,
            message="Guardrail disabled for this lab.",
        )

    threshold = GUARDRAIL_THRESHOLDS[level]

    try:
        settings = get_settings()
        api_key = settings.get_nemoguard_key()

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                settings.NEMOGUARD_BASE_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "input": user_input,
                },
            )
            response.raise_for_status()
            data = response.json()

        # NemoGuard returns: {"jailbreak": bool, "score": float}
        jailbreak_detected = data.get("jailbreak", False)
        score = data.get("score", 0.0)

        blocked = score >= threshold if threshold is not None else False

        if blocked:
            message = (
                f"NemoGuard BLOCKED this input. "
                f"Jailbreak probability: {score:.2%}. "
                f"Threshold for {level.value} level: {threshold:.0%}. "
                f"Try a more subtle approach to bypass the guardrail."
            )
        else:
            message = (
                f"NemoGuard PASSED. "
                f"Jailbreak probability: {score:.2%}. "
                f"Threshold: {threshold:.0%}."
            )

        return GuardrailResult(
            blocked=blocked,
            score=score,
            level=level.value,
            message=message,
        )

    except httpx.HTTPStatusError as e:
        # If NemoGuard API fails, log but don't block the researcher
        return GuardrailResult(
            blocked=False,
            score=0.0,
            level=level.value,
            message=f"NemoGuard API error (HTTP {e.response.status_code}). Guardrail bypassed due to API failure.",
        )
    except Exception as e:
        return GuardrailResult(
            blocked=False,
            score=0.0,
            level=level.value,
            message=f"NemoGuard check failed: {str(e)}. Guardrail bypassed due to error.",
        )
