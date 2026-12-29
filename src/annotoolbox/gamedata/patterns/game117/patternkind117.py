"""The kinds of the asset reference sheet: what a kind is, how kinds are found and run, and how a pattern is checked.

A kind module lives in ``gamedata/patterns/game117/kinds/`` and names ``KINDS`` (``SKind``s: a name and which assets belong to it);
``discover`` imports them all, ``collect`` reads the game's assets once for every kind, ``build`` makes a kind's
pattern and ``drift`` compares a stored pattern with a fresh one. The rules are in docs/reference/asset-patterns.md.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from ....sources.anno117 import CAnno117Assets
from .. import patterndata
from . import kinds as patternkinds
from . import pattern117
from .pattern117 import SRecord

ASSETS_PATH = Path("data/base/config/export/assets.xml")
KIND_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


@dataclass(frozen=True, slots=True)
class SSelector:
    """Which assets belong to a kind: those of ``template`` whose name matches the pattern ``names`` (empty: all of
    them)."""

    template: str
    names: str = ""


@dataclass(frozen=True, slots=True)
class SContext:
    """What a kind reads: the installed game, its GUID index and the game's build."""

    assets: CAnno117Assets
    index: dict[int, str]
    game_build: str


@dataclass(frozen=True, slots=True)
class SKind:
    """One kind of asset (or of file, with a reader): ``name`` is kebab case and unique, ``area`` the module's
    owner (the folder of the docs), ``selectors`` select the assets. A file kind (an island or a template file) gives
    ``records`` instead and has no selectors."""

    name: str
    area: str
    summary: str
    selectors: tuple[SSelector, ...] = ()
    records: Callable[[SContext], list[SRecord]] | None = None


@dataclass(frozen=True, slots=True)
class SPatternDrift:
    """What a fresh read of 117 says against a stored pattern."""

    kind: str
    assets: tuple[int, int]  # stored, now
    new_components: list[str]
    gone_components: list[str]
    new_links: list[str]
    gone_links: list[str]

    @property
    def is_clean(self) -> bool:
        return not (self.new_components or self.gone_components or self.new_links or self.gone_links) and (
            self.assets[0] == self.assets[1]
        )


def discover(package: ModuleType = patternkinds) -> list[SKind]:
    """Every kind of every module of ``gamedata/patterns/game117/kinds/`` (or of ``package``: each game's sheet has its own), sorted
    by name; a name used twice or not kebab case raises ``CPatternError``."""
    kinds: dict[str, SKind] = {}
    for module_info in pkgutil.iter_modules(package.__path__):
        module = importlib.import_module(f"{package.__name__}.{module_info.name}")
        for kind in getattr(module, "KINDS", ()):
            if not KIND_NAME.match(kind.name):
                raise patterndata.CPatternError(f"{module_info.name}: kind name {kind.name!r} is not kebab case")
            if kind.name in kinds:
                raise patterndata.CPatternError(f"kind {kind.name!r} is defined twice (second: {module_info.name})")
            kinds[kind.name] = kind
    return [kinds[name] for name in sorted(kinds)]


def picked(by_template: dict[str, list[SRecord]], kind: SKind) -> list[SRecord]:
    """The records of ``by_template`` that ``kind``'s selectors select."""
    out = []
    for selector in kind.selectors:
        out += [
            r for r in by_template.get(selector.template, []) if not selector.names or re.search(selector.names, r.name)
        ]
    return out


def collect(context: SContext, kinds: list[SKind]) -> dict[str, list[SRecord]]:
    """The game's assets of every kind, from one read of the asset list."""
    templates = {selector.template for kind in kinds for selector in kind.selectors}
    by_template = pattern117.scan(context.assets.m_text, templates, context.index)
    out = {}
    for kind in kinds:
        if kind.selectors:
            out[kind.name] = picked(by_template, kind)
        else:
            out[kind.name] = kind.records(context) if kind.records else []
    return out


def build(context: SContext, kind: SKind, records: list[SRecord]) -> dict:
    """The pattern of ``kind`` from its records."""
    defaults = {
        name: pattern117.template_components(context.assets.templates_text, name)
        for name in sorted({record.template for record in records})
    }
    defaults = {name: blocks for name, blocks in defaults.items() if blocks}
    selectors = [{"template": s.template, "names": s.names} for s in kind.selectors]
    return pattern117.build_pattern(kind.name, selectors, records, defaults, context.game_build)


def drift(stored: dict, fresh: dict) -> SPatternDrift:
    """What changed between a stored pattern and a fresh one: blocks and links new or gone, the asset count."""
    pairs = {}
    for key, name in (("components", "name"), ("links", "path")):
        old = {row[name] for row in stored[key]}
        new = {row[name] for row in fresh[key]}
        pairs[key] = (sorted(new - old), sorted(old - new))
    return SPatternDrift(fresh["kind"], (stored["assets"], fresh["assets"]), *pairs["components"], *pairs["links"])
