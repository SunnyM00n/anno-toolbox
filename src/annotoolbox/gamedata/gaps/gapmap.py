"""The system gap map: each system of one game held against another game's systems, from the stored system files.

``build_gap_map("2070", "117")`` reads the system files of the four sheets (117, 2070, 1800, 2205), matches every system
of the game to the systems of ``against`` and of the other games by shared templates, tags and Lua classes (plus the
system's name and area, and the relations an ``SExtras`` states), and classifies it: ``against`` has it, a sibling has
it, or only this game. ``gaps.gapmaprender`` writes the tables. What names another game (the sentences of the sheets, the
planned cores) comes in as ``SExtras``; without it the map holds the files only. Nothing here reads a game.
"""

from __future__ import annotations

import dataclasses
import math
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from ..patterns import patterndata
from ..patterns.game117 import patternsystem117

GAMES = ("117", "2070", "1800", "2205")
SYSTEM_DIRS = {game: patterndata.systems_dir(game) for game in GAMES}
VALUE_TAG = "="  # 2205 names a value by a tag that starts with it; the match drops it
MIN_SHARED = 3  # [I] shared templates, tags and Lua classes that make a match strong: no game's data fixes it
_SHEET_FACT = "Against 117:"
_SHEET_WORDS = re.compile(r"\b(KEPT|RESHAPED|DROPPED)\b")
_SHEET_VERBS = re.compile(r"\b(kept|dropped|removed|has none|has no|reshaped|changed the shape)\b", re.IGNORECASE)
_SHEET_PROSE = re.compile(r"\b117\b[^.]{0,60}?" + _SHEET_VERBS.pattern, re.IGNORECASE)
_SHEET_PROSE_WORD = {
    "kept": "KEPT",
    "reshaped": "RESHAPED",
    "changed the shape": "RESHAPED",
    "dropped": "DROPPED",
    "removed": "DROPPED",
    "has none": "DROPPED",
    "has no": "DROPPED",
}
_SHEET_ORDER = ("KEPT", "RESHAPED", "DROPPED")

Item = tuple[str, str]  # (kind, name): a template, a tag, a Lua class, a system name or an area


@dataclass(frozen=True, slots=True)
class SCoreFeed:
    """One core a system would feed: ``scope`` (island, session), ``supply`` (balance, range), ``transfers`` and what the
    core must generalise; ``is_candidate`` when no design names the system for this core."""

    core: str
    scope: str
    supply: str
    transfers: str
    generalise: str
    is_candidate: bool = False


@dataclass(frozen=True, slots=True)
class SAnalogue:
    """A system that is ``target_system`` of ``target_game`` under another name, with the reason."""

    target_game: str
    target_system: str
    note: str


def _no_facts(game: str, system: str, facts: list[str]) -> list[str]:
    return list(facts)


@dataclass(frozen=True)
class SExtras:
    """What a caller knows beyond the system files: ``facts(game, system, own)`` puts back the sentences that name
    another game, ``analogues`` lists systems that are another game's under a different name, ``cores`` the planned
    cores a system would feed. The map without them holds the files only."""

    facts: Callable[[str, str, list[str]], list[str]] = _no_facts
    analogues: Mapping[tuple[str, str], Sequence[SAnalogue]] = field(default_factory=dict)
    cores: Mapping[tuple[str, str], tuple[SCoreFeed, ...]] = field(default_factory=dict)


NO_EXTRAS = SExtras()


class EMatchLevel(Enum):
    """How firm a match is: shared items, a stated relation, the same name or area with an item, or nothing."""

    STRONG = "strong"
    STATED = "stated"
    NAMED = "named"
    NONE = "none"


class EGapClass(Enum):
    """Where a system stands against the other game: it has it, a sibling has it, or only this game does."""

    HAS_IT = "has-it"
    SIBLING_HAS_IT = "sibling-has-it"
    ONLY_THIS_GAME = "only-this-game"


_RANK = {EMatchLevel.STRONG: 3, EMatchLevel.STATED: 2, EMatchLevel.NAMED: 1, EMatchLevel.NONE: 0}


@dataclass(frozen=True, slots=True)
class SGapSystem:
    """One stored system file as the matcher sees it; a tag is kept without 2205's value mark."""

    game: str
    name: str
    area: str
    summary: str
    templates: frozenset[str]
    tags: frozenset[str]
    lua_classes: frozenset[str]
    facts: tuple[str, ...]

    def content_items(self) -> frozenset[Item]:
        return frozenset(
            [("template", name) for name in self.templates]
            + [("tag", name) for name in self.tags]
            + [("lua", name) for name in self.lua_classes]
        )

    def all_items(self) -> frozenset[Item]:
        return self.content_items() | {("system", self.name), ("area", self.area)}


@dataclass(frozen=True, slots=True)
class SMatch:
    """One system of another game that matches, with the shared items as the evidence (heaviest first)."""

    game: str
    system: str
    level: EMatchLevel
    score: float  # the shared items' weight over the lighter system's weight
    templates: tuple[str, ...]
    tags: tuple[str, ...]
    lua_classes: tuple[str, ...]
    is_same_name: bool
    is_same_area: bool
    note: str = ""

    @property
    def shared_count(self) -> int:
        return len(self.templates) + len(self.tags) + len(self.lua_classes)


@dataclass(frozen=True, slots=True)
class SGapRow:
    """A system with its best match against ``against``, the best match in each sibling game, its class, what the
    sheet's own fact says of 117 and the cores it would feed."""

    system: SGapSystem
    against: SMatch | None
    siblings: tuple[SMatch, ...]
    gap_class: EGapClass
    sheet_words: tuple[str, ...]
    sheet_fact: str
    sheet_check: str
    cores: tuple[SCoreFeed, ...]


@dataclass(frozen=True, slots=True)
class SGapMap:
    game: str
    against: str
    rows: tuple[SGapRow, ...]


def _names(rows: object, key: str, where: str) -> list[str]:
    if not isinstance(rows, list):
        raise patterndata.CPatternError(f"{where}: a list of entries was expected")
    names = []
    for row in rows:
        value = row.get(key) if isinstance(row, dict) else None
        if not isinstance(value, str) or not value:
            raise patterndata.CPatternError(f"{where}: an entry has no {key!r}")
        names.append(value)
    return names


def _system_of(game: str, file: dict, where: str, extras: SExtras) -> SGapSystem:
    name = file.get("system")
    if not isinstance(name, str) or not name:
        raise patterndata.CPatternError(f"{where}: no system name")
    area = file.get("area")
    facts = file.get("facts", [])
    templates = _names(file["features"], "template", where) + _names(file.get("ui_features", []), "template", where)
    return SGapSystem(
        game=game,
        name=name,
        area=area if isinstance(area, str) and area else name,
        summary=str(file.get("summary", "")),
        templates=frozenset(templates),
        tags=frozenset(tag.lstrip(VALUE_TAG) for tag in _names(file["participants"], "tag", where)),
        lua_classes=frozenset(_names(file.get("lua", []), "class", where)),
        facts=tuple(extras.facts(game, name, [fact for fact in facts if isinstance(fact, str)]))
        if isinstance(facts, list)
        else (),
    )


def load_systems(game: str, system_dir: Path | None = None, extras: SExtras = NO_EXTRAS) -> list[SGapSystem]:
    """The systems of one game's stored files, by file name; an unknown game, an empty folder or a damaged file raises
    ``CContractError``."""
    if game not in SYSTEM_DIRS:
        raise patterndata.CPatternError(f"no game {game!r} (one of {', '.join(GAMES)})")
    folder = system_dir or SYSTEM_DIRS[game]
    paths = sorted(folder.glob("*.json")) if folder.is_dir() else []
    if not paths:
        raise patterndata.CPatternError(f"no system files of {game} in {folder}")
    systems = []
    for path in paths:
        file = patternsystem117.read(path.stem, folder)
        if file is None:
            raise patterndata.CPatternError(f"system file {path} vanished while it was read")
        systems.append(_system_of(game, file, str(path), extras))
    return systems


def item_weights(corpus: Iterable[SGapSystem]) -> dict[Item, float]:
    """The weight of each item over the corpus: the rarer an item, the more a shared one says."""
    systems = list(corpus)
    counts = Counter(item for system in systems for item in system.all_items())
    return {item: math.log(1 + len(systems) / count) for item, count in counts.items()}


def _heaviest(items: Iterable[Item], weights: Mapping[Item, float]) -> list[str]:
    return [name for _, name in sorted(items, key=lambda item: (-weights.get(item, 0.0), item[1]))]


def _level_of(shared_count: int, is_same_name: bool, is_same_area: bool) -> EMatchLevel:
    if shared_count >= MIN_SHARED:
        return EMatchLevel.STRONG
    if is_same_name or is_same_area:
        return EMatchLevel.NAMED
    return EMatchLevel.NONE


def compare(source: SGapSystem, target: SGapSystem, weights: Mapping[Item, float]) -> SMatch:
    """What ``source`` and ``target`` share, and how firm that is."""
    content = source.content_items() & target.content_items()
    is_same_name, is_same_area = source.name == target.name, source.area == target.area
    shared = set(content)
    if is_same_name:
        shared.add(("system", source.name))
    if is_same_area:
        shared.add(("area", source.area))
    lighter = min(sum(weights[item] for item in side.all_items()) for side in (source, target))
    score = sum(weights[item] for item in shared) / lighter if lighter else 0.0
    by_kind = {kind: [item for item in content if item[0] == kind] for kind in ("template", "tag", "lua")}
    return SMatch(
        game=target.game,
        system=target.name,
        level=_level_of(len(content), is_same_name, is_same_area),
        score=round(score, 3),
        templates=tuple(_heaviest(by_kind["template"], weights)),
        tags=tuple(_heaviest(by_kind["tag"], weights)),
        lua_classes=tuple(_heaviest(by_kind["lua"], weights)),
        is_same_name=is_same_name,
        is_same_area=is_same_area,
    )


def _stated(source: SGapSystem, match: SMatch, extras: SExtras) -> SMatch:
    """``match`` raised to a stated relation when ``extras.analogues`` names this pair."""
    for analogue in extras.analogues.get((source.game, source.name), ()):
        if (analogue.target_game, analogue.target_system) == (match.game, match.system):
            if _RANK[match.level] < _RANK[EMatchLevel.STATED]:
                return dataclasses.replace(match, level=EMatchLevel.STATED, note=analogue.note)
            return dataclasses.replace(match, note=analogue.note)
    return match


def best_match(
    source: SGapSystem, targets: Sequence[SGapSystem], weights: Mapping[Item, float], extras: SExtras = NO_EXTRAS
) -> SMatch | None:
    """The firmest match among ``targets`` (then the higher score, then the name); ``None`` when nothing at all is
    shared."""
    best: SMatch | None = None
    for target in sorted(targets, key=lambda system: system.name):
        match = _stated(source, compare(source, target, weights), extras)
        if match.level is EMatchLevel.NONE and not match.shared_count:
            continue
        if best is None or (_RANK[match.level], match.score) > (_RANK[best.level], best.score):
            best = match
    return best


def sheet_verdict(facts: Sequence[str]) -> tuple[tuple[str, ...], str]:
    """What the system's own sheet says of 117 (``KEPT``, ``RESHAPED``, ``DROPPED``, in that order) and the sentence;
    empty when no fact says it."""
    for fact in facts:
        found = set(_SHEET_WORDS.findall(fact)) if fact.startswith(_SHEET_FACT) else set()
        if found:
            return tuple(word for word in _SHEET_ORDER if word in found), fact
    for fact in facts:
        if _SHEET_PROSE.search(fact):
            found = {_SHEET_PROSE_WORD[verb.lower()] for verb in _SHEET_VERBS.findall(fact)}
            return tuple(word for word in _SHEET_ORDER if word in found), fact
    return (), ""


def classify(against: SMatch | None, siblings: Sequence[SMatch]) -> EGapClass:
    """``against`` has it with any match above nothing; else a sibling does; else only this game."""
    if against is not None and against.level is not EMatchLevel.NONE:
        return EGapClass.HAS_IT
    if any(match.level is not EMatchLevel.NONE for match in siblings):
        return EGapClass.SIBLING_HAS_IT
    return EGapClass.ONLY_THIS_GAME


def sheet_check(gap_class: EGapClass, words: Sequence[str]) -> str:
    """``differs`` when the match and a one-sided sheet verdict contradict, ``agrees`` when they fit, else empty."""
    if not words:
        return ""
    has_it = gap_class is EGapClass.HAS_IT
    if has_it and set(words) == {"DROPPED"}:
        return "differs"
    if not has_it and "DROPPED" not in words:
        return "differs"
    return "agrees"


def _row(
    source: SGapSystem,
    corpus: Mapping[str, list[SGapSystem]],
    against: str,
    weights: Mapping[Item, float],
    extras: SExtras,
) -> SGapRow:
    match = best_match(source, corpus[against], weights, extras)
    siblings = [
        found
        for game in GAMES
        if game not in (source.game, against)
        for found in [best_match(source, corpus[game], weights, extras)]
        if found is not None
    ]
    gap_class = classify(match, siblings)
    words, fact = sheet_verdict(source.facts) if against == "117" else ((), "")
    return SGapRow(
        system=source,
        against=match,
        siblings=tuple(siblings),
        gap_class=gap_class,
        sheet_words=words,
        sheet_fact=fact,
        sheet_check=sheet_check(gap_class, words),
        cores=extras.cores.get((source.game, source.name), ()),
    )


def build_gap_map(
    game: str, against: str = "117", folders: Mapping[str, Path] | None = None, extras: SExtras = NO_EXTRAS
) -> SGapMap:
    """The gap map of ``game`` against ``against``; ``folders`` replaces a game's system folder (tests), ``extras`` is
    what the caller knows beyond the files."""
    if game == against or game not in GAMES or against not in GAMES:
        raise patterndata.CPatternError(f"cannot hold {game!r} against {against!r}: two different games of {GAMES}")
    folders = folders or {}
    corpus = {name: load_systems(name, folders.get(name), extras) for name in GAMES}
    weights = item_weights(system for systems in corpus.values() for system in systems)
    return SGapMap(game, against, tuple(_row(system, corpus, against, weights, extras) for system in corpus[game]))


def class_counts(gap_map: SGapMap) -> dict[EGapClass, int]:
    """How many systems fall in each class (every class is present)."""
    counts = Counter(row.gap_class for row in gap_map.rows)
    return {gap_class: counts.get(gap_class, 0) for gap_class in EGapClass}


def level_counts(gap_map: SGapMap) -> dict[EMatchLevel, int]:
    """How many of the systems that ``against`` has match at each level."""
    counts = Counter(row.against.level for row in gap_map.rows if row.gap_class is EGapClass.HAS_IT and row.against)
    return {level: counts.get(level, 0) for level in EMatchLevel if level is not EMatchLevel.NONE}
