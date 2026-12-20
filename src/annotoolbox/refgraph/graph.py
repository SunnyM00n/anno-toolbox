"""The reference graph of a game: which file names which, built once over the whole tree and kept beside the game.

``build(tree, cache, progress)`` is the entry (from the cache when it was made for the same stamp), ``CRefGraph`` answers
``referenced_by(path)``, ``references(path)`` and ``users(path)`` (the viewer's "Used by") and ``verdicts(paths)``
classes every file (``rules``: the whole chain from the entry points); ``unreferenced_csv`` writes the files no live
file names. docs/guides/references.md.
"""

from __future__ import annotations

import bisect
import csv
import io
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from ..infra import keptplace, keptservice, keptstore
from ..models.fileusers import SAssetUse
from ..sources import gameplace, gametree
from . import rules, scan
from .wwise import CWwiseIndex

VERSION = 2  # of the kept graph: bump when what is kept changes
# read-only browsing: the graph of the build before may be shown while the new one is scanned (285 s for 117)
KIND = keptstore.register(keptstore.SKind("refgraph", VERSION, "install", True, "indexes"))
Progress = Callable[[int, int], None]
READ_ERRORS = (OSError, ValueError, KeyError)  # a file the archives cannot give: skipped, the scan goes on


@dataclass
class CRefGraph:
    """The edges by source: a file (or ``file#guid``, an asset inside an asset file) -> the files it names (sorted).
    For an asset, ``names`` gives its name and ``fields`` the element each target is the value of (parallel to the
    targets; an asset none of whose names stand alone in an element has none)."""

    m_game: str = ""
    m_stamp: str = ""
    m_forward: dict[str, list[str]] = field(default_factory=dict)
    m_scanned: int = 0  # files read
    m_names: dict[str, str] = field(default_factory=dict)
    m_fields: dict[str, list[str]] = field(default_factory=dict)
    _m_reverse: dict[str, list[str]] | None = field(default=None, repr=False)
    _m_by_file: dict[str, list[str]] | None = field(default=None, repr=False)

    @property
    def reverse(self) -> dict[str, list[str]]:
        """The files named -> who names them."""
        if self._m_reverse is None:
            rev: dict[str, list[str]] = {}
            for source, targets in self.m_forward.items():
                for target in targets:
                    rev.setdefault(target, []).append(source)
            self._m_reverse = rev
        return self._m_reverse

    def referenced_by(self, path: str) -> list[str]:
        """What names ``path``: files, and ``file#guid`` for an asset inside an asset file."""
        return sorted(self.reverse.get(path, []))

    def references(self, path: str) -> list[str]:
        """The files ``path`` names (the assets inside it included)."""
        return sorted(self._targets(path))

    def _targets(self, path: str) -> set[str]:
        if self._m_by_file is None:  # a file -> its sources (itself and the assets inside it), once
            by_file: dict[str, list[str]] = {}
            for source in self.m_forward:
                by_file.setdefault(scan.split_source(source)[0], []).append(source)
            self._m_by_file = by_file
        return {target for member in self._m_by_file.get(path, []) for target in self.m_forward[member]}

    def users(self, path: str) -> tuple[list[str], list[SAssetUse]]:
        """Who names ``path``, for the viewer's "Used by": the files, and the assets (with the element they name it in)."""
        files, assets = [], []
        for source in self.referenced_by(path):
            file, guid = scan.split_source(source)
            if not guid:
                files.append(file)
                continue
            fields = self.m_fields.get(source)
            element = fields[bisect.bisect_left(self.m_forward[source], path)] if fields else ""
            assets.append(SAssetUse(int(guid), self.m_names.get(source, ""), element, file))
        return files, assets

    @property
    def named(self) -> set[str]:
        """The files some other file names."""
        return set(self.reverse)

    def verdicts(self, paths: Iterable[str]) -> dict[str, str]:
        """Each path's class (``rules.CLASSES``): what a live file names is referenced, what only unused files name is
        orphaned."""
        paths = list(paths)
        return rules.classify(paths, self.named, rules.reachable(paths, self._targets))

    def to_json(self) -> dict:
        return {"version": VERSION, "game": self.m_game, "stamp": self.m_stamp, "scanned": self.m_scanned,
                "forward": self.m_forward, "names": self.m_names, "fields": self.m_fields}  # fmt: skip

    @classmethod
    def from_json(cls, data: dict) -> CRefGraph:
        return cls(data.get("game", ""), data.get("stamp", ""), dict(data["forward"]), int(data.get("scanned", 0)),
                   dict(data.get("names", {})), dict(data.get("fields", {})))  # fmt: skip


def scan_tree(tree, progress: Progress | None = None) -> CRefGraph:
    """The graph of ``tree`` (a ``sources.gametree.CGameTree``): every carrier read once, every bank by its media ids."""
    graph = CRefGraph(tree.m_game, tree.m_stamp)
    files, bank_files = scan.carriers(tree.m_paths), scan.banks_of(tree.m_paths)
    wwise = CWwiseIndex(bank_files, tree.exists, tree.read)
    patterns, resolver = scan.name_patterns(tree.m_paths), scan.CResolver(tree.exists, tree.m_game, tree.m_paths, wwise)
    total = len(files) + len(bank_files)
    elements: dict[str, dict[str, str]] = {}  # asset -> target -> the element it is the value of
    for index, path in enumerate(files):
        try:
            data = tree.read(path)
        except READ_ERRORS:
            continue
        if len(data) > scan.SKIP_BYTES:
            continue
        graph.m_scanned += 1
        for ref in scan.file_refs(data, path, patterns, resolver):
            label = scan.asset_label(path, ref.guid)
            graph.m_forward.setdefault(label, []).append(ref.file)
            if ref.guid:
                graph.m_names[label] = ref.asset
                if ref.field:
                    elements.setdefault(label, {}).setdefault(ref.file, ref.field)
        if progress is not None and index % 1000 == 0:
            progress(index, total)
    for index, bank in enumerate(bank_files):
        try:
            found = scan.bank_refs(bank, tree.read(bank), tree.exists, tree.read)
        except READ_ERRORS:
            continue
        graph.m_scanned += 1
        if found:
            graph.m_forward[bank] = found
        if progress is not None:
            progress(len(files) + index, total)
    graph.m_forward = {source: sorted(set(targets)) for source, targets in graph.m_forward.items()}
    graph.m_fields = {
        asset: [target_elements.get(target, "") for target in graph.m_forward[asset]]
        for asset, target_elements in elements.items()
    }
    return graph


def _key(tree) -> keptstore.SKey:
    folder = getattr(tree, "m_folder", None)
    install = keptstore.install_id(folder) if folder is not None else ""
    return keptstore.SKey(tree.m_stamp, tree.m_game, install, tree.m_stamp)


def cache_file(tree) -> Path | None:
    """Where ``tree``'s kept graph lies: in the place of its game build (``infra/keptplace``, ``loose`` for a tree that
    is no install); None for a tree without a stamp."""
    place = gameplace.place_of_tree(tree)
    return place.entry(KIND, "references") if place is not None else None


def cached(tree, cache: Path | None) -> CRefGraph | None:
    """The kept graph of ``tree`` when ``cache`` (a kept entry) was made for the same stamp, else None."""
    if cache is None or not tree.m_stamp:
        return None
    data = keptstore.read(cache, KIND, _key(tree))
    return _graph_of(data)


def _graph_of(data: object) -> CRefGraph | None:
    if not isinstance(data, dict):
        return None
    try:
        return CRefGraph.from_json(data)
    except (ValueError, TypeError, KeyError):
        return None


def previous(tree, cache: Path | None) -> tuple[CRefGraph, str] | None:
    """The graph of an earlier build of the game and that build's name, to browse while the new one is scanned (it may
    be wrong for files the update changed); None where there is none."""
    place = gameplace.place_of_tree(tree)
    if place is None or cache is None:
        return None
    found = keptservice.previous(KIND, place, _key(tree), "references")
    graph = _graph_of(found[0]) if found is not None else None
    return (graph, found[1]) if graph is not None and found is not None else None


def build(tree, cache: Path | None = None, progress: Progress | None = None) -> CRefGraph:
    """The graph of ``tree``, from ``cache`` (a kept entry) when it was made for the same stamp, else scanned and kept."""
    if cache is None or not tree.m_stamp:
        return scan_tree(tree, progress)
    scanned: list[CRefGraph] = []

    def scan() -> dict:
        scanned.append(scan_tree(tree, progress))
        return scanned[0].to_json()

    data = keptservice.fetch(cache, KIND, _key(tree), scan)
    return scanned[0] if scanned else _graph_of(data) or scan_tree(tree, progress)


def _build_ahead(game: str, folder: Path) -> None:
    """The game's graph, scanned and kept (a build ahead after an update; 117 takes minutes)."""
    tree = gametree.open_game(game, folder, keptplace.install_folder_of(game, folder))
    build(tree, cache_file(tree))


keptservice.register_ahead(keptservice.SAheadJob("reference-graph", tuple(gametree.GAMES), _build_ahead, rank=9))


def unreferenced(graph: CRefGraph, paths: Iterable[str]) -> list[str]:
    """The paths no live file names (the classes ``rules.UNUSED``), sorted."""
    return unused(graph.verdicts(paths))


def unused(verdicts: dict[str, str]) -> list[str]:
    """The paths of the classes ``rules.UNUSED`` among ``verdicts``, sorted."""
    return sorted(path for path, verdict in verdicts.items() if verdict in rules.UNUSED)


def unreferenced_csv(tree, graph: CRefGraph, verdicts: dict[str, str] | None = None) -> str:
    """The list as CSV text: path, suffix, the archive it is read from, the class (unreferenced, or orphaned: only
    named by unused files). "No reference found in the data" only: the program may still load a file."""
    verdicts = verdicts if verdicts is not None else graph.verdicts(tree.m_paths)
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["path", "suffix", "archive", "class"])
    for path in unused(verdicts):
        writer.writerow([path, scan.suffix_of(path), tree.origin(path) or "", verdicts[path]])
    return out.getvalue()
