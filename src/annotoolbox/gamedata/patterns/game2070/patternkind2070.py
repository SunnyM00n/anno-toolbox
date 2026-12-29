"""The kinds of 2070's asset sheet: finding them, reading the install once for all of them, making a kind's pattern.

A kind module lives in ``gamedata/patterns/game2070/kinds/`` and names ``KINDS`` (``patternkind117.SKind``: a name, an area and the
selectors by template and name). ``discover`` imports them, ``collect`` picks the records of every kind from one
``pattern2070.scan``, ``build`` makes the pattern (``pattern117.build_pattern``, so the stored files and the drift
have one format for every game), ``uncovered`` lists the templates no kind names. The command is
``anno-toolbox patterns 2070`` (docs/reference/asset-patterns.md).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection
from pathlib import Path

from ..game117 import pattern117, patternkind117
from ..game117.pattern117 import SRecord
from ..game117.patternkind117 import SKind, SSelector
from . import kinds as assetkinds2070
from . import pattern2070


def kind(name: str, area: str, summary: str, *templates: str) -> SKind:
    """A kind of every asset of ``templates`` (the kind modules' one-line form)."""
    return SKind(name, area, summary, tuple(SSelector(template) for template in templates))


def discover() -> list[SKind]:
    """Every kind of every module of ``gamedata/patterns/game2070/kinds/``, sorted by name."""
    return patternkind117.discover(assetkinds2070)


def collect(sheet: pattern2070.SSheet, kinds: list[SKind]) -> dict[str, list[SRecord]]:
    """The records of every kind, from one read of the install's assets."""
    templates = {selector.template for kind in kinds for selector in kind.selectors}
    by_template = pattern2070.scan(sheet, templates)
    return {kind.name: patternkind117.picked(by_template, kind) for kind in kinds}


def build(sheet: pattern2070.SSheet, kind: SKind, records: list[SRecord]) -> dict:
    """The pattern of ``kind`` from its records, with the blocks its templates give every asset."""
    defaults = {record.template: sheet.template_blocks.get(record.template, []) for record in records}
    selectors = [{"template": s.template, "names": s.names} for s in kind.selectors]
    return pattern117.build_pattern(
        kind.name, selectors, records, {name: blocks for name, blocks in defaults.items() if blocks}, sheet.game_build
    )


def update(sheet: pattern2070.SSheet, kinds: list[SKind], pattern_dir: Path | None = None) -> list[str]:
    """Write the pattern file of every kind that holds assets; the report lines say what was written and what is empty."""
    folder = pattern_dir or pattern2070.PATTERN_DIR
    folder.mkdir(parents=True, exist_ok=True)
    records = collect(sheet, kinds)
    lines = []
    for one in kinds:
        if not records[one.name]:
            lines.append(f"pattern {one.name}: no assets in this install, no file")
            continue
        pattern = build(sheet, one, records[one.name])
        pattern117.pattern_path(one.name, folder).write_text(
            pattern117.render_pattern(pattern), encoding="utf-8", newline="\n"
        )
        lines.append(
            f"pattern {one.name}: {pattern['assets']} assets, {len(pattern['components'])} blocks, {len(pattern['links'])} links"
        )
    return lines


def check(
    sheet: pattern2070.SSheet,
    kinds: list[SKind],
    pattern_dir: Path | None = None,
    known: Collection[str] | None = None,
) -> list[str]:
    """What a fresh read of the install says against the stored patterns: lines per kind that drifted, a kind with
    assets and no file, and a stored file no kind names. ``known`` is the names of every kind of the package (default:
    2070's), so checking one kind does not call the other kinds' files strays; the selected ones count as known too.
    Empty: nothing drifted."""
    folder = pattern_dir or pattern2070.PATTERN_DIR
    records = collect(sheet, kinds)
    lines = []
    for one in kinds:
        stored = pattern117.read_pattern(one.name, folder)
        if stored is None:
            if records[one.name]:
                lines.append(f"pattern {one.name}: no file (run update)")
            continue
        drift = patternkind117.drift(stored, build(sheet, one, records[one.name]))
        if not drift.is_clean:
            lines.append(f"pattern {one.name}: assets {drift.assets[0]} -> {drift.assets[1]}")
            for label, names in (
                ("new block", drift.new_components),
                ("gone block", drift.gone_components),
                ("new link", drift.new_links),
                ("gone link", drift.gone_links),
            ):
                lines += [f"  {label}: {name}" for name in names]
    named = {one.name for one in kinds} | set(known if known is not None else (one.name for one in discover()))
    lines += [
        f"pattern file {path.name}: no kind names it"
        for path in sorted(folder.glob("*.json"))
        if path.stem not in named
    ]
    return lines


def uncovered(sheet: pattern2070.SSheet, kinds: list[SKind]) -> dict[str, int]:
    """The templates of the install's assets that no kind names, with how many assets use each."""
    named = {selector.template for kind in kinds for selector in kind.selectors}
    counts = Counter(asset.template for asset in sheet.assets if asset.template not in named)
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))
