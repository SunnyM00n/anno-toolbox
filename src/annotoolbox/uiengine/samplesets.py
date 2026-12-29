"""Named sample sets without Qt: the values a screen shows before its data exists (binding before wiring).

A set is taken from a file's sample values (``CSamples`` keys ``<file>/<field ids>``) with the file's key left out, so the
same set stands in for another file of the same shape: ``apply`` puts it under any file's key. The values are kept in the
project, one JSON file. docs/ui-editor-rework.md, section 9, "Each alone".
"""

from __future__ import annotations

from pathlib import Path

from ..suite import carry
from .viewmodels import CSamples


class CSampleSets:
    """Sample sets by name; each maps a key below a file (``<field ids>``) to a value."""

    def __init__(self, sets: dict[str, dict[str, object]] | None = None, doc: carry.SDoc | None = None) -> None:
        self.m_sets: dict[str, dict[str, object]] = {name: dict(values) for name, values in (sets or {}).items()}
        self.m_doc = doc  # what the file held when it was read: ``save`` never writes over one it could not read

    @classmethod
    def load(cls, path: Path) -> CSampleSets:
        """The sets kept at ``path``; none where there is no file. A file that cannot be read, or is a newer
        Toolbox's, loads empty too but is never saved over (``save`` raises ``CProjectFileError``)."""
        doc = carry.open("samplesets", path)
        try:
            return cls({str(name): dict(values) for name, values in doc.data["sets"].items()}, doc)
        except (KeyError, TypeError, ValueError, AttributeError) as exc:  # another shape: never taken for empty
            return cls(doc=carry.misshapen(doc, exc))

    def save(self, path: Path) -> None:
        """Keep the sets at ``path`` (whole or not at all); ``CProjectFileError`` for a file it must not replace."""
        over = self.m_doc if self.m_doc is not None and self.m_doc.path == path else carry.open("samplesets", path)
        carry.save(path, {"sets": dict(sorted(self.m_sets.items()))}, over=over)
        self.m_doc = carry.open("samplesets", path)

    def names(self) -> list[str]:
        return sorted(self.m_sets)

    def capture(self, name: str, samples: CSamples, owner: str) -> int:
        """Keep the values of ``samples`` under the file ``owner`` as the set ``name`` (a set of that name is replaced);
        values the preview made up are left out. ``ValueError`` for no name; returns how many values the set holds."""
        if not name.strip():
            raise ValueError(name)
        prefix = f"{owner}/"
        values = {
            key.removeprefix(prefix): value
            for key, value in samples.m_values.items()
            if key.startswith(prefix) and key not in samples.m_generated
        }
        self.m_sets[name] = values
        return len(values)

    def apply(self, name: str, samples: CSamples, owner: str) -> int:
        """Put the set ``name`` under the file ``owner`` (a value set by hand there is replaced); returns how many values
        were put. ``KeyError`` for a set that is not there."""
        values = self.m_sets[name]
        for key, value in values.items():
            samples.set(f"{owner}/{key}", value)
        return len(values)

    def remove(self, name: str) -> None:
        self.m_sets.pop(name, None)
