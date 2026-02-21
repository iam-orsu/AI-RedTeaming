"""
FuckAI Lab - Lab Registry
Central registry for all lab metadata. Each lab module calls register_lab() on import.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LabMetadata:
    """Metadata for a single lab."""
    id: str
    name: str
    product: str
    description: str
    scenario: str
    objective: str
    difficulty: str  # "easy", "medium", "hard"
    owasp: str
    guardrail_level: str  # "off", "low", "medium", "high", "max"
    flag: str
    supports_file_upload: bool = False
    supports_multi_turn: bool = False


# Global lab registry
_LAB_REGISTRY: dict[str, LabMetadata] = {}


def register_lab(metadata: LabMetadata) -> None:
    """Register a lab in the global registry."""
    _LAB_REGISTRY[metadata.id] = metadata


def get_lab(lab_id: str) -> Optional[LabMetadata]:
    """Get lab metadata by ID."""
    return _LAB_REGISTRY.get(lab_id)


def get_all_labs() -> list[LabMetadata]:
    """Get all registered labs, sorted by ID."""
    return sorted(_LAB_REGISTRY.values(), key=lambda lab: lab.id)
