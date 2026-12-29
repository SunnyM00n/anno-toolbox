"""Our items, without Qt: the manifest of each item the editor makes, the project's catalogue of them and the used-in index.

An item of ours (layer L3) is a template or a composition of shared parts that Phoenix lacks. ``SManifest`` records what it
adds, the gap search made before it, what it is made of, its needs, its sources and its evidence; ``problems`` refuses a
manifest; ``CCatalogue`` keeps a project and game's manifests in one JSON file. docs/ui-editor-rework.md, section 7.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from ..formats import phoenixedit
from ..infra.i18n import tr
from ..suite import carry
from . import recipes

NONE_FITS, USES_EXISTING = "none", "existing"  # a gap search's verdicts: nothing fits, or an existing item does
REF_SIZE = 21  # a set reference: the flag 1, the type hash, the GUID


@dataclass(frozen=True)
class SGapStep:
    """One purpose searched: what was looked for, where (``searched``), what turned up (``found``: GUIDs) and the
    verdict."""

    purpose: str
    searched: tuple[str, ...]
    found: tuple[str, ...]
    verdict: str


@dataclass(frozen=True)
class SManifest:
    """The record next to an item's file. ``recipe`` is the recipe that made it, ``result`` the dated in-game result
    ("" until one is entered). A ``is_seed`` item was made before the editor kept manifests: it has no gap search."""

    name: str
    guid: str
    adds: str
    search: tuple[SGapStep, ...]
    made_of: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    evidence: str = recipes.INFERRED
    result: str = ""
    recipe: str = ""
    is_seed: bool = False


def to_dict(manifest: SManifest) -> dict:
    """The JSON record of a manifest (``from_dict`` reads it back)."""
    return {
        "name": manifest.name,
        "guid": manifest.guid,
        "adds": manifest.adds,
        "search": [
            {
                "purpose": step.purpose,
                "searched": list(step.searched),
                "found": list(step.found),
                "verdict": step.verdict,
            }
            for step in manifest.search
        ],
        "made_of": list(manifest.made_of),
        "needs": list(manifest.needs),
        "sources": list(manifest.sources),
        "evidence": manifest.evidence,
        "result": manifest.result,
        "recipe": manifest.recipe,
        "is_seed": manifest.is_seed,
    }


def from_dict(data: Mapping) -> SManifest:
    """A manifest from its JSON record; a field the record lacks takes its default."""
    steps = tuple(
        SGapStep(
            step["purpose"],
            tuple(step.get("searched", ())),
            tuple(step.get("found", ())),
            step.get("verdict", NONE_FITS),
        )
        for step in data.get("search", ())
    )
    return SManifest(
        data["name"],
        data["guid"].lower(),
        data.get("adds", ""),
        steps,
        tuple(data.get("made_of", ())),
        tuple(data.get("needs", ())),
        tuple(data.get("sources", ())),
        data.get("evidence", recipes.INFERRED),
        data.get("result", ""),
        data.get("recipe", ""),
        bool(data.get("is_seed", False)),
    )


def problems(manifest: SManifest, held: Collection[str], taken: Collection[str] = ()) -> list[str]:
    """What refuses a manifest: no name, a GUID that is no GUID or is held by the library, the game or another item
    (``held``, ``taken``: lower-case GUIDs), no sentence on what it adds, no gap search (a seed item is excused), a
    step that names nothing it searched, an unknown evidence tag, a part it is made of that nothing holds."""
    found = []
    if not manifest.name.strip():
        found.append(tr("ui.item_no_name"))
    try:
        uuid.UUID(manifest.guid)
    except ValueError:
        found.append(tr("ui.item_bad_guid", guid=manifest.guid))
    else:
        if manifest.guid.lower() in held or manifest.guid.lower() in taken:
            found.append(tr("ui.item_guid_taken", guid=manifest.guid))
    if not manifest.adds.strip():
        found.append(tr("ui.item_no_adds"))
    if not manifest.search and not manifest.is_seed:
        found.append(tr("ui.item_no_search"))
    found += [tr("ui.item_search_empty", purpose=step.purpose) for step in manifest.search if not step.searched]
    if manifest.evidence not in recipes.TAGS:
        found.append(tr("ui.item_bad_evidence", tag=manifest.evidence))
    known = {*held, *taken, manifest.guid.lower()}
    found += [tr("ui.item_made_of_missing", guid=guid) for guid in manifest.made_of if guid.lower() not in known]
    return found


class CCatalogue:
    """The items of ours of one project and game, by GUID, in the order they were added."""

    def __init__(self, manifests: Iterable[SManifest] = ()) -> None:
        self.m_items: dict[str, SManifest] = {manifest.guid: manifest for manifest in manifests}
        self.m_doc: carry.SDoc | None = None  # what the file held when it was read (``save`` checks it)

    @classmethod
    def load(cls, path: Path) -> CCatalogue:
        """The catalogue kept at ``path``; empty where there is none. A file that cannot be read, or is a newer
        Toolbox's, loads empty too but is never saved over (``save`` raises ``CProjectFileError``)."""
        doc = carry.open("items", path)
        try:
            found = cls(from_dict(item) for item in doc.data["items"])
        except (KeyError, TypeError, ValueError) as exc:  # another shape: never taken for empty
            found, doc = cls(), carry.misshapen(doc, exc)
        found.m_doc = doc
        return found

    def save(self, path: Path) -> None:
        """Keep the catalogue at ``path`` (whole or not at all); ``CProjectFileError`` for a file it must not replace."""
        path.parent.mkdir(parents=True, exist_ok=True)
        over = self.m_doc if self.m_doc is not None and self.m_doc.path == path else carry.open("items", path)
        carry.save(path, {"items": [to_dict(manifest) for manifest in self.m_items.values()]}, over=over)
        self.m_doc = carry.open("items", path)

    def guids(self) -> frozenset[str]:
        return frozenset(self.m_items)

    def get(self, guid: str) -> SManifest | None:
        return self.m_items.get(guid.lower())

    def add(self, manifest: SManifest, held: Collection[str]) -> None:
        """Add an item; ``ValueError`` with the reasons when ``problems`` refuses it (``held``: the GUIDs of the
        library and the game)."""
        found = problems(manifest, held, {guid for guid in self.m_items if guid != manifest.guid})
        if found:
            raise ValueError("\n".join(found))
        self.m_items[manifest.guid] = manifest

    def remove(self, guid: str) -> None:
        self.m_items.pop(guid.lower(), None)

    def seed(self, manifests: Iterable[SManifest]) -> None:
        """Offer items made before the editor kept manifests; one the catalogue already has is left as it is."""
        for manifest in manifests:
            self.m_items.setdefault(manifest.guid, manifest)


def used_in(users: Mapping[str, list[tuple[str, str]]], guid: str) -> list[str]:
    """The files that place the item ``guid`` (``users``: the files' index, ``(file, instance name)`` by GUID), sorted
    and each once. An edit to the item puts each of them back to "to check"."""
    return sorted({user for user, _name in users.get(guid, ()) if user})


def made_of(root: dict, held: Collection[str], own: str = "") -> tuple[str, ...]:
    """The shared parts a widget file refers to by asset reference: the GUIDs among ``held`` (the library's and the
    game's), each once and sorted; ``own`` (the file's own GUID) left out."""
    found = set()
    for node in phoenixedit.walk(root):
        for entry in node["fields"]:
            raw = entry.get("raw")
            if raw and len(raw) == REF_SIZE and raw[0] == 1:
                guid = str(uuid.UUID(bytes_le=bytes(raw[5:21])))
                if guid in held and guid != own.lower():
                    found.add(guid)
    return tuple(sorted(found))
