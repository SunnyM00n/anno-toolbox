"""Synthetic placed widgets for the interaction components' tests: hits with component values and frames of them."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import layout
from annotoolbox.uiengine.playstate import SHit


def hit(name: str, values: dict | None = None, at: tuple[float, float] = (0.0, 0.0), size=(100.0, 100.0),
        parent: tuple = (), clips: tuple = ()) -> SHit:  # fmt: skip
    """A widget ``name`` of ``size`` with its top left at ``at`` (reference space), inside the placing ``parent``."""
    element = SimpleNamespace(kind="container", template=f"t-{name}", node={"fields": []}, name=name)
    return SHit((1.0, 0.0, 0.0, 1.0, *at), size, (*parent, (name, None)), None, element, values or {}, clips)


def frame_of(*hits: SHit) -> layout.SFrame:
    return layout.SFrame((1920.0, 1080.0), hits=list(hits))
