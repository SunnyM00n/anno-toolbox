"""Anno 2070's part of the texture intake: which game paths may be replaced and which are normal maps
(docs/texture-intake.md "The game parts"). ``intake(path)`` is the set the option or ``ANNO_TEXTURE_INTAKE_DIR`` names,
with 2070's rules; ``textureintake`` is the game-neutral core.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..models.textures.imagehead import kind_of
from . import textureintake

NORMAL_MAP = re.compile(r"_norm(?:_\d+)?\.[a-z]+$")  # 2070 names its normal maps <name>_norm_<level>.dds


def is_texture(key: str) -> bool:
    """Whether a 2070 path may be replaced: any picture file (2070 keeps no island data as pictures)."""
    return kind_of(key) is not None


def map_kind(key: str) -> str:
    """``normal`` for a 2070 normal map, else ``colour``."""
    return textureintake.NORMAL if NORMAL_MAP.search(key) else textureintake.COLOR


def intake(path: Path | None) -> textureintake.CTextureIntake | None:
    """The set ``path`` names (else ``ANNO_TEXTURE_INTAKE_DIR``) with 2070's rules; None: the intake is off."""
    return textureintake.from_option(path, is_texture=is_texture, map_kind=map_kind)
