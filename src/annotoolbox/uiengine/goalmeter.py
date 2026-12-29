"""The goal meter and "Replace with our own", without Qt (docs/ui-editor-rework.md, section 3).

``SMeter`` counts the content of the game that a scene still reaches (what a provider found: kind, GUID, the file of ours
that refers to it); content named by value is not counted, and the meter says so. ``compatibility`` holds a file of ours
against the widget file it would replace in one container: every property id the open file uses on the instance, every
binding path that goes through it and every value given to it must exist in ours with the same type. ``replace`` places the
other file in every such container and keeps the values that still fit.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field

from ..formats import phoenixedit, phoenixfields
from ..infra.i18n import tr
from . import bindings, byname, elements, innerrefs

WIDGET = "widget"  # the kind of a widget file: the one kind that can be replaced


@dataclass(frozen=True)
class SReach:
    """One file of the game a scene reaches: its ``kind``, ``guid`` and the ``referrer`` (the file of ours that names it)."""

    kind: str
    guid: str
    referrer: str
    title: str = ""


@dataclass
class SMeter:
    """What a scene reaches; ``by_name_counted`` is False until the by-name pass exists (texts, picture ids, sounds)."""

    reached: list[SReach] = field(default_factory=list)
    by_name: list[byname.SByName] = field(default_factory=list)  # the game's names a file writes by value
    by_name_counted: bool = False

    def by_kind(self) -> dict[str, int]:
        """The files reached, once each, by kind."""
        once = {(each.kind, each.guid) for each in self.reached}
        return dict(sorted(Counter(kind for kind, _guid in once).items()))

    def total(self) -> int:
        return sum(self.by_kind().values())

    def is_replaceable(self, each: SReach) -> bool:
        return each.kind == WIDGET


def merged(meters: list[SMeter]) -> SMeter:
    """One meter over several files: each reach and each name once (by kind, file, referrer and widget); counted by name
    only where every meter counted."""
    reached = {(each.kind, each.guid, each.referrer): each for meter in meters for each in meter.reached}
    names = {(each.kind, each.value, each.referrer, each.where): each for meter in meters for each in meter.by_name}
    return SMeter(list(reached.values()), list(names.values()), all(meter.by_name_counted for meter in meters))


@dataclass(frozen=True)
class SCandidate:
    """A file of ours that might replace one of the game's: where it comes from (``table``, ``item`` or ``file``) and the
    reasons it does not fit (none: it fits)."""

    guid: str
    title: str
    source: str
    problems: tuple[str, ...] = ()

    @property
    def fits(self) -> bool:
        return not self.problems


def property_types(root: dict) -> dict[int, int]:
    """A file's custom properties: UniqueId -> property type."""
    return {info["uid"]: info["type"] for info in map(bindings.property_info, bindings.custom_properties(root))}


def instances_of(top: elements.SElement | None, guid: str) -> list[elements.SElement]:
    """The containers of the open file that place the file ``guid``."""
    if top is None:
        return []
    return [
        each for each in top.walk() if each.kind == "container" and phoenixfields.get(each.node, "Template") == guid
    ]


def uses_on(root: dict, instance: elements.SElement) -> tuple[set[int], set[str], set[int]]:
    """What the open file asks of the file a container places: the property ids its bindings read or write on it, the
    instances inside it that its binding paths go through, and the property ids it gave values to."""
    mine, inside = set(), set()
    for end in bindings.read(root).ends:
        steps = [guid for _mode, guid in end.steps if guid]
        if instance.guid not in steps:
            continue
        after = steps[steps.index(instance.guid) + 1 :]
        inside.update(after)
        if not after and end.ids:
            mine.add(end.ids[0])
    given = {
        int(path[0])
        for value in phoenixedit.objects(instance.node, "PropertyValues")
        if (path := phoenixfields.get(value, "PropertyIdPath", []) or [])
    }
    return mine, inside, given


def compatibility(root: dict, instance: elements.SElement, theirs: dict, ours: dict) -> list[str]:
    """Why ``ours`` cannot stand where ``theirs`` is placed by ``instance`` in the file ``root``: a line for each property
    id the file uses that ours lacks or holds as another type, and each inner instance a binding goes through that ours
    lacks. Empty: it fits."""
    mine, inside, given = uses_on(root, instance)
    their_types, our_types = property_types(theirs), property_types(ours)
    ours_ids = set(innerrefs.unique_ids(ours)) | set(our_types)
    problems = []
    for uid in sorted(mine | given):
        if uid not in ours_ids:
            problems.append(tr("ui.replace_missing_property", uid=f"{uid:08x}"))
        elif uid in their_types and uid in our_types and their_types[uid] != our_types[uid]:
            problems.append(tr("ui.replace_type_differs", uid=f"{uid:08x}"))
    held = innerrefs.held_by_guid(ours)
    problems += [tr("ui.replace_missing_instance", guid=guid) for guid in sorted(inside) if guid not in held]
    return problems


def candidates(
    root: dict,
    instances: list[elements.SElement],
    theirs: dict,
    options: Iterable[tuple[str, str, str, dict]],
) -> list[SCandidate]:
    """Each of ``options`` (guid, title, source, its root) held against the file the containers place, the problems of
    every container together; the ones that fit first."""
    found = []
    for guid, title, source, option_root in options:
        problems = dict.fromkeys(line for each in instances for line in compatibility(root, each, theirs, option_root))
        found.append(SCandidate(guid, title, source, tuple(problems)))
    return sorted(found, key=lambda each: (not each.fits, each.title.lower()))


def replace(doc, instances: Iterable[elements.SElement], guid: str, ours: dict) -> int:
    """Place the file ``guid`` (its root ``ours``) in each container, one edit: a value given to a property of the old file
    stays where ours has that property, the rest go. Returns how many containers changed. ``ValueError`` where placing it
    would place the open file in itself."""
    chosen = [each.node for each in instances]
    ours_ids = set(innerrefs.unique_ids(ours)) | set(property_types(ours))
    doc.place_over(
        chosen, guid, lambda value: (phoenixfields.get(value, "PropertyIdPath", []) or [None])[0] in ours_ids
    )
    return len(chosen)
