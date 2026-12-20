"""The 117 preview's measured value (``measured``): the shared record with the game builds of its values as its default."""

from __future__ import annotations

from dataclasses import dataclass

from ...infra.measuredrecord import SMeasuredRecord

BUILD_30, BUILD_301 = "392218104", "388925432"  # update 3.0 and 3.0.1: the builds of the values
BOTH = f"{BUILD_30} and {BUILD_301}"


@dataclass(frozen=True)
class SMeasured(SMeasuredRecord):
    build: str = BOTH
