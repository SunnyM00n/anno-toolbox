"""The game regions of a port as data: where a region keeps its islands, how its pool asset names it, and what its
vanilla islands name most (material set, ambient, vegetation set).

``region_of(game, path)`` tells an island's region from its game path; ``regions(game)`` lists a game's. A game's
module (``regions117``, ``regions1800``) calls ``register``; the registered games share one engine generation, the one
porting between regions works within (``generation``; island-regions "The regions").
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SRegion:
    game: str
    key: str
    label: str  # shown through tr()
    island_region: str  # the pool asset's IslandRegion (an engine enum)
    folder: str  # where a ported island of this region goes (a game path)
    material_set: str  # rd3d MaterialSetFileName, "" for the engine's default (1800's Old World)
    ambient: str  # SessionSettings GlobalAmbientName
    vegetation: str  # SessionSettings VegetationPropSetName
    pattern: str  # a regular expression an island's game path of this region matches
    sub_region: str = ""  # 1800's IslandSubRegion
    prefix: str = ""  # 1800's region prefix of an island's name

    @property
    def id(self) -> str:
        """``<game>:<key>``, as the command line and the edit files name a region."""
        return f"{self.game}:{self.key}"


_g_regions: dict[str, tuple[SRegion, ...]] = {}
_g_words: dict[str, tuple[str, ...]] = {}


def register(game: str, found: tuple[SRegion, ...], words: tuple[str, ...]) -> None:
    """A game's regions, and the words they put into asset names; registering a game again replaces it."""
    _g_regions[game] = found
    _g_words[game] = words


def generation() -> tuple[str, ...]:
    """The games with regions: an island moves between them (``islandkit.ports.gametransfer``)."""
    return tuple(_g_regions)


def every_region() -> list[SRegion]:
    return [region for found in _g_regions.values() for region in found]


def regions(game: str) -> list[SRegion]:
    return list(_g_regions.get(game, ()))


def region(region_id: str) -> SRegion:
    """The region ``<game>:<key>``; ``KeyError`` for an unknown one."""
    found = next((candidate for candidate in every_region() if candidate.id == region_id), None)
    if found is None:
        raise KeyError(region_id)
    return found


def region_of(game: str, path: str) -> SRegion | None:
    """The region of the island at the game path ``path``, None when its path names none (a scenario's island)."""
    low = path.replace("\\", "/").lower()
    return next((candidate for candidate in regions(game) if re.search(candidate.pattern, low)), None)


def same_look(region_a: SRegion, region_b: SRegion) -> bool:
    """Whether two regions draw an island alike (one game, set, ambient and vegetation): Cape Trelawney and the Old
    World differ only in their pool, so the island itself does not change between them."""
    return (region_a.game, region_a.material_set, region_a.ambient, region_a.vegetation) == (
        region_b.game,
        region_b.material_set,
        region_b.ambient,
        region_b.vegetation,
    )


def plain_name(name: str, game: str) -> str:
    """An asset's name with its game's region words taken out, lower case and single-spaced."""
    low = f" {name.lower()} "
    for word in _g_words.get(game, ()):
        low = low.replace(word, " ")
    return " ".join(re.sub(r"[_|]+", " ", low).split())
