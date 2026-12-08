"""A synthetic game and a set of higher-resolution replacements for it (docs/texture-intake.md): PNG pictures written
into a ``data0`` folder and a set folder, read through ``CSourceTree``."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np

from annotoolbox.sources import textureintake2070
from annotoolbox.sources.overlay import CSourceTree


def png_bytes(pixels: np.ndarray) -> bytes:
    """``(h, w, 4)`` uint8 as a PNG file."""
    from PIL import Image

    out = io.BytesIO()
    Image.fromarray(pixels, "RGBA").save(out, "PNG")
    return out.getvalue()


def enlarged(pixels: np.ndarray, scale: int = 2) -> np.ndarray:
    """The picture ``scale`` times as large on each side, nearest neighbour: the expected pixels are known."""
    return np.repeat(np.repeat(pixels, scale, axis=0), scale, axis=1)


def write_files(root: Path, files: dict[str, bytes]) -> Path:
    """Each game path below ``root`` with its bytes."""
    for rel, data in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
    return root


def intake_tree(folder: Path, game: dict[str, bytes], replacements: dict[str, bytes] | None = None) -> CSourceTree:
    """A game of ``game``'s files read as it is, or through a set of ``replacements``."""
    root = folder / "game"
    write_files(root / "data0", game)
    if replacements is None:
        return CSourceTree(root)
    return CSourceTree(root, intake=textureintake2070.intake(write_files(folder / "set", replacements)))
