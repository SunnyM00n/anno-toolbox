"""``mod lint`` rules N01 to N04: what a mod's ``Include`` operations do (docs/engine-modloader.md, "Include").

``lint_includes(mod, nested, has_base)`` follows every ``Include`` from each patch file the way the loader reads it: a
``File`` with a leading ``/`` is relative to the mod's folder, any other is relative to the including file's folder, and the
file is read from the mod only, never from the game's archives. Includes nest with no depth limit and no guard against
a cycle, so a cycle runs until the stack is gone and the game crashes at load (N01, error, with the chain). N02 (error) is a
target the mod does not hold, N03 (warning) one that is a game file (it is not found), N04 (info) a chain deeper than
``DEEP``.
"""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Collection
from pathlib import Path
from xml.parsers import expat

from ..modloader.mods import patch_target
from .modlintfinding import SFinding

CODE_CYCLE, CODE_MISSING, CODE_GAME, CODE_DEEP = "N01", "N02", "N03", "N04"
DEEP = 8  # a chain of more includes than this is listed (info)
HOLDERS = ("ModOps", "Group")  # the elements an operation (and so an Include) stands directly under


def includes_in(path: Path) -> list[tuple[str, int]]:
    """(``File``, line) of every ``Include`` of the document that the loader follows (none with ``Skip``)."""
    found: list[tuple[str, int]] = []
    stack: list[str] = []
    parser = expat.ParserCreate()

    def start(name: str, attributes: dict[str, str]) -> None:
        if name == "Include" and all(parent in HOLDERS for parent in stack) and "Skip" not in attributes:
            found.append((attributes.get("File", ""), parser.CurrentLineNumber))
        stack.append(name)

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda name: stack.pop()
    try:
        parser.Parse(path.read_bytes(), True)
    except (expat.ExpatError, OSError):
        pass  # the XML rules say so; the includes read before the error stay
    return found


def resolve(including: str, ref: str) -> str:
    """The mod-relative path ``ref`` names from the file ``including`` (a path leaving the mod starts with ``..``)."""
    rel = ref.lstrip("/") if ref.startswith("/") else posixpath.join(posixpath.dirname(including), ref)
    return posixpath.normpath(rel)


class _CWalk:
    def __init__(self, mod: Path, has_base: Callable[[str], bool] | None) -> None:
        self.mod, self.has_base = mod, has_base
        self.findings: list[SFinding] = []
        self.done: dict[str, list[str]] = {}  # file -> the longest chain of includes below it
        self.cycles: set[frozenset[str]] = set()
        self.missing: set[tuple[str, int, str]] = set()

    def edges(self, rel: str) -> list[tuple[str, int, str]]:
        return [(ref, line, resolve(rel, ref)) for ref, line in includes_in(self.mod / rel) if ref]

    def unfound(self, rel: str, line: int, ref: str, target: str) -> None:
        if (rel, line, ref) in self.missing:
            return
        self.missing.add((rel, line, ref))
        where = f"{rel}:{line}"
        if self.has_base is not None and not target.startswith("..") and self.has_base(target):
            message = (
                f"Include {ref!r} names the game's file {target}: an include is read from the mod's folder only, "
                "so it is not found and its operations are missing"
            )
            self.findings.append(SFinding(CODE_GAME, where, message, is_unverified=True))
            return
        message = (
            f"Include {ref!r} is not in the mod ({target}): a leading '/' is the mod's folder, any other path is "
            "relative to this file, and the game's own files are never read; its operations are missing"
        )
        self.findings.append(SFinding(CODE_MISSING, where, message, is_unverified=True, level="error"))

    def walk(self, rel: str, chain: list[str]) -> list[str]:
        """The longest chain of includes below ``rel`` (without ``rel``); cycles and missing targets are reported."""
        if rel in self.done:
            return self.done[rel]
        deepest: list[str] = []
        for ref, line, target in self.edges(rel):
            if target.startswith("..") or not (self.mod / target).is_file():
                self.unfound(rel, line, ref, target)
            elif target in chain:
                loop = [*chain[chain.index(target) :], target]
                if (key := frozenset(loop)) not in self.cycles:
                    self.cycles.add(key)
                    self.findings.append(
                        SFinding(
                            CODE_CYCLE,
                            f"{rel}:{line}",
                            "Include cycle: " + " -> ".join(loop) + ": includes nest with no guard, so the game "
                            "runs out of stack and crashes at load",
                            is_unverified=True,
                            level="error",
                        )
                    )
            else:
                below = [target, *self.walk(target, [*chain, target])]
                deepest = max(deepest, below, key=len)
        if not any(rel in loop for loop in map(set, self.cycles)):  # a node of a cycle is not memoised
            self.done[rel] = deepest
        return deepest


def lint_includes(
    mod: Path, nested: Collection[Path] = (), has_base: Callable[[str], bool] | None = None
) -> list[SFinding]:
    """N01 to N04 for the patch files of ``mod`` (not those of the nested mods in ``nested``)."""
    walk = _CWalk(mod, has_base)
    deep: list[SFinding] = []
    for path in sorted(mod.rglob("*.xml")):
        rel = path.relative_to(mod).as_posix()
        if not path.is_file() or patch_target(rel) is None or any(p in nested for p in path.resolve().parents):
            continue
        below = walk.walk(rel, [rel])
        if len(below) > DEEP:
            chain = " -> ".join([rel, *below])
            deep.append(
                SFinding(
                    CODE_DEEP,
                    rel,
                    f"includes nest {len(below)} deep ({chain}): nothing limits it, but each is a read of its own",
                    level="info",
                )
            )
    return [*walk.findings, *deep]
