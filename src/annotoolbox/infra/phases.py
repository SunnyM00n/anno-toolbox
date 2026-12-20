"""The seconds each step of a long run took, said on one line at its end (docs/build-cache.md, "Phase times").

``CPhases.time(name)`` wraps a step; ``line(title)`` is the line printed once the steps are done. A step timed twice
adds up. Used by the merge (``modbuild/mergeflow``) and the branch build (``branch/producers/branchform2070``).
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import Iterator


class CPhases:
    """The steps of a run in the order they first ran, with their seconds."""

    def __init__(self) -> None:
        self.m_seconds: dict[str, float] = {}

    @contextlib.contextmanager
    def time(self, name: str) -> Iterator[None]:
        """Time the block under ``name``; a block that raises is counted as well."""
        started = time.perf_counter()
        try:
            yield
        finally:
            self.m_seconds[name] = self.m_seconds.get(name, 0.0) + time.perf_counter() - started

    def line(self, title: str) -> str:
        """``title: step 1.2s, step 3.4s``; the title alone when nothing was timed."""
        if not self.m_seconds:
            return title
        return f"{title}: " + ", ".join(f"{name} {seconds:.1f}s" for name, seconds in self.m_seconds.items())
