"""A policy answer that carries a reason, for BaseService.authorize()."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""

    def __bool__(self) -> bool:  # lets old `if policy.can_x():` code keep working
        return self.allowed

    @classmethod
    def allow(cls) -> "Decision":
        return cls(True, "")

    @classmethod
    def deny(cls, reason: str) -> "Decision":
        return cls(False, reason)
