"""Stand-ins for what an interface engine hands the shared core: its picture effects."""

from __future__ import annotations

from types import SimpleNamespace


class FakeEffects:
    """An engine's effects that change nothing: no effect moves, and every soft mask's step has the same ends."""

    STEP_SECONDS = 0.05
    SOFT_ENDS = (0.3, 0.1)

    def moving(self, effects: dict) -> bool:
        return False

    def apply(self, rgba, effects: dict, seconds: float = 0.0):
        return rgba

    def apply_linear(self, rgba, effects: dict, seconds: float = 0.0):
        return rgba

    def soft_ends(self, values: dict) -> tuple[float, float]:
        return self.SOFT_ENDS

    def soft_step(self, alpha, values: dict):
        return alpha


class FakeDds:
    """A DDS of three levels, 256, 128 and 64 pixels wide, each filled with its own level number."""

    def __init__(self, _data) -> None:
        self.m_info = SimpleNamespace(mips=3)

    def size_of(self, mip: int):
        return (256 >> mip, 256 >> mip)

    def level(self, mip: int):
        import numpy as np

        return np.full((256 >> mip, 256 >> mip, 4), mip, dtype=np.uint8)
