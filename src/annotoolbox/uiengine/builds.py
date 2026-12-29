"""The game build each UI file of a project was read from, without Qt: kept in one JSON file beside the project's UI files.

``CBuilds.record(path, build)`` notes the build a file was saved against; ``older(build)`` lists the files saved against
another build, so a later open can say which files a game update may have changed. docs/ui-editor-rework.md, section 12.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from ..suite import carry


class CBuilds:
    """Project file path -> the game build it was saved against."""

    def __init__(self, recorded: dict[str, str] | None = None, doc: carry.SDoc | None = None) -> None:
        self.m_builds: dict[str, str] = dict(recorded or {})
        self.m_doc = doc  # what the file held when it was read: ``save`` never writes over one it could not read

    @classmethod
    def load(cls, path: Path) -> CBuilds:
        """The record kept at ``path``; empty where there is none. A file that cannot be read, or is a newer
        Toolbox's, loads empty too but is never saved over (``save`` raises ``CProjectFileError``)."""
        doc = carry.open("builds", path)
        try:
            return cls({str(file): str(build) for file, build in doc.data["builds"].items()}, doc)
        except (KeyError, TypeError, AttributeError) as exc:  # JSON of another shape: never taken for empty
            return cls(doc=carry.misshapen(doc, exc))

    def check(self, path: Path) -> None:
        """Raise ``CProjectFileError`` when ``save`` would refuse now (so a caller can refuse before other writes)."""
        over = self.m_doc if self.m_doc is not None and self.m_doc.path == path else carry.open("builds", path)
        if over.state in (carry.DAMAGED, carry.NEWER):
            raise carry.CProjectFileError(over.reason)

    def save(self, path: Path) -> None:
        """Keep the record at ``path`` (whole or not at all); ``CProjectFileError`` for a file it must not replace."""
        path.parent.mkdir(parents=True, exist_ok=True)
        over = self.m_doc if self.m_doc is not None and self.m_doc.path == path else carry.open("builds", path)
        carry.save(path, {"builds": dict(sorted(self.m_builds.items()))}, over=over)
        self.m_doc = carry.open("builds", path)

    def record(self, file: str, build: str | None) -> None:
        """Note ``build`` for ``file``; an unknown build (None, "") leaves the record as it was."""
        if build:
            self.m_builds[file] = build

    def older(self, build: str | None, files: Iterable[str] | None = None) -> list[str]:
        """The files (among ``files``, all when None) recorded against a build other than ``build``, sorted. With no
        current build nothing can be said."""
        if not build:
            return []
        wanted = set(files) if files is not None else None
        return sorted(
            file for file, recorded in self.m_builds.items() if recorded != build and (wanted is None or file in wanted)
        )
