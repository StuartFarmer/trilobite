"""Shared replay configuration objects."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class QueueConfig:
    """Tunable queue behavior for simulated order entry."""

    placement_ahead_fraction: float = 1.0
    optimistic_cancel_probability: float = 0.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.placement_ahead_fraction <= 1.0:
            raise ValueError("placement_ahead_fraction must be between 0 and 1")
        if not 0.0 <= self.optimistic_cancel_probability <= 1.0:
            raise ValueError(
                "optimistic_cancel_probability must be between 0 and 1"
            )
