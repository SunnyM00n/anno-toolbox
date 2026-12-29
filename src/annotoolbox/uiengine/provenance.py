"""The provenance sidecar, without Qt: which source node each instance of a converted scene was made from.

A Phoenix file has no place to say where an instance came from, so a conversion writes a sidecar beside the project's
converted scene: one ``SLink`` per instance (its name, the source's key, the source's file and the node in it, and the
grade of the link). ``CLinks`` answers both ways, which the Two views dock needs for linked selection; a scene with no
sidecar has no links and the dock links nothing. docs/ui-editor-rework.md, section 8.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..suite import carry
from ..uimodel.evidence import EEvidence, SProvenance

VERSION = carry.current_of("provenance")  # the sidecar's layout


@dataclass(frozen=True)
class SLink:
    """An instance of the converted scene and the source node it was made from; ``grade`` is the letter of
    ``EEvidence`` (``F``: read from a file)."""

    instance: str
    source: str
    file: str
    node: str
    grade: str = EEvidence.FILE.value


def link_of(instance: str, provenance: SProvenance | None, grade: EEvidence = EEvidence.FILE) -> SLink | None:
    """The link of an instance made from ``provenance``; None for a node that has none."""
    if provenance is None:
        return None
    return SLink(instance, provenance.source, provenance.file, provenance.node, grade.value)


class CLinks:
    """The links of one converted scene, by instance and by source node."""

    def __init__(self, scene: str = "", links: Iterable[SLink] = ()) -> None:
        self.m_scene = scene  # the converted scene's key
        self.m_links = list(links)
        self._m_by_instance = {link.instance: link for link in self.m_links}

    def __len__(self) -> int:
        return len(self.m_links)

    def source_of(self, instance: str) -> SLink | None:
        """The source node an instance was made from."""
        return self._m_by_instance.get(instance)

    def instances_of(self, file: str, node: str) -> list[str]:
        """The instances made from one source node (a node may be written as more than one instance)."""
        return [link.instance for link in self.m_links if link.file == file and link.node == node]

    def to_dict(self) -> dict:
        return {
            "format": VERSION,
            "scene": self.m_scene,
            "links": [
                {"instance": link.instance, "source": link.source, "file": link.file, "node": link.node,
                 "grade": link.grade}
                for link in self.m_links
            ],
        }  # fmt: skip

    @classmethod
    def from_dict(cls, data: dict) -> CLinks:
        return cls(
            str(data.get("scene", "")),
            (
                SLink(
                    str(row["instance"]),
                    str(row.get("source", "")),
                    str(row.get("file", "")),
                    str(row.get("node", "")),
                    str(row.get("grade", EEvidence.FILE.value)),
                )
                for row in data.get("links", ())
            ),
        )


def sidecar_path(folder: Path, scene: str) -> Path:
    """Where the sidecar of the converted scene ``scene`` is kept under ``folder``."""
    return folder / f"{scene}.provenance.json"


def save(links: CLinks, folder: Path) -> Path:
    """Keep the sidecar of ``links`` under ``folder`` (whole or not at all)."""
    path = sidecar_path(folder, links.m_scene)
    path.parent.mkdir(parents=True, exist_ok=True)
    # The sidecar is regenerated, so a damaged one is kept beside it; a newer layout's is refused.
    over = _checked(carry.open("provenance", path))
    carry.save(path, links.to_dict(), over=over, should_set_aside=True, should_keep_unknown=False)
    return path


def _checked(doc: carry.SDoc) -> carry.SDoc:
    """`doc` as damaged when its data is not the layout `CLinks` reads (the save then sets it aside)."""
    if doc.is_trusted:
        try:
            CLinks.from_dict(doc.data)
        except (KeyError, TypeError, AttributeError) as exc:
            return carry.misshapen(doc, exc)
    return doc


def load(folder: Path, scene: str) -> CLinks:
    """The sidecar of ``scene`` under ``folder``; no links where there is none or it cannot be read or is of another
    layout."""
    doc = carry.open("provenance", sidecar_path(folder, scene))
    if not doc.is_trusted:
        return CLinks(scene)
    try:
        return CLinks.from_dict(doc.data)
    except (KeyError, TypeError, AttributeError):
        return CLinks(scene)  # `save` sets such a file aside (`_checked`)
