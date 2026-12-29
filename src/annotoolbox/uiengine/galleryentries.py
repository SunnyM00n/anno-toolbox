"""The Gallery's entries: what can be added to a UI file, taken only from the game's files and the project's - the
four basic kinds, every widget file, and the Widget Library's items - grouped by name and by use, and searched.

``entries(files, library)`` lists them, ``groups(found, recent)`` orders them into the groups a person picks from,
``search(found, text)`` filters; ``scenes_using`` is the use count's source, the index of who places which file
(``uifiles.CUiFiles.m_users``). No category is made by hand. docs/apps/ui-editor.md, "The Gallery".
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ..infra.i18n import N_, tr
from . import layers
from . import library as widget_library
from .items import SManifest

INSTANCE, FILE = "instance", "file"  # an entry's ``what``; a library item's is its kind ("Component", "Effect" ...)
BASIC_KINDS = (  # the four basic kinds an instance can be, and what each is
    ("image", N_("ui.a_picture")),
    ("label", N_("ui.a_text")),
    ("container", N_("ui.widget_file_placed_here")),
    ("video", N_("ui.a_video")),
)
ATTACHED = ("Component", "Effect")  # the library kinds a double click attaches to the selected element
FILES, BY_USE, PROJECT, RECENT, BASIC = "files", "use", "project", "recent", "basic"  # the groups' keys
OURS = "ours"  # the group of the project's own items (layer L3)
GROUP_TITLES = {
    FILES: N_("ui.gallery_group_files"),
    BY_USE: N_("ui.gallery_group_use"),
    PROJECT: N_("ui.gallery_group_project"),
    OURS: N_("ui.gallery_group_ours"),
    RECENT: N_("ui.gallery_group_recent"),
    BASIC: N_("ui.gallery_group_basic"),
    "Component": N_("ui.components_n"),
    "Widget type": N_("ui.widget_types_n"),
    "Effect": N_("ui.effects_n"),
    "Enum": N_("ui.enums_n"),
    "Game object": N_("ui.game_objects_n"),
}


@dataclass(frozen=True)
class SEntry:
    """One thing of the Gallery: ``what`` and ``which`` say what adding it adds (a basic kind, a widget file's key,
    a library item's GUID); ``scenes`` are the scenes that show a widget file, ``words`` what the search reads."""

    what: str
    which: str
    title: str
    note: str = ""
    scenes: tuple[str, ...] = ()
    is_project: bool = False
    words: str = ""
    layer: str = ""  # ``layers``: "" for a basic kind, which is no file or item of a layer

    @property
    def is_file(self) -> bool:
        return self.what == FILE


@dataclass(frozen=True)
class SGroup:
    """A group a person picks: its key (``GROUP_TITLES`` names it) and its entries in the order they are shown."""

    key: str
    entries: tuple[SEntry, ...]


def scenes_using(files) -> dict[str, tuple[str, ...]]:
    """The scenes that show each file, through the files that place it (``m_users``; empty before that index is
    read): by file key, the scenes' keys sorted."""
    found: dict[str, frozenset] = {}

    def of(key: str, above: tuple[str, ...]) -> tuple[frozenset, bool]:
        """The scenes above ``key`` and whether a cycle cut the walk short (such a result is the asked file's only)."""
        if key in found:
            return found[key], False
        scenes: set[str] = set()
        was_cut = False
        for user, _name in files.m_users.get(key, ()):
            entry = files.m_entries.get(user)
            if entry is None:
                continue
            if user == key or user in above:  # a file that places itself, at any depth
                was_cut = True
            elif entry.is_scene:
                scenes.add(user)
            else:
                more, cut = of(user, (*above, key))
                scenes |= more
                was_cut = was_cut or cut
        if not was_cut or not above:
            found[key] = frozenset(scenes)
        return frozenset(scenes), was_cut

    return {key: tuple(sorted(of(key, ())[0])) for key in files.m_entries}


def would_cycle(files, key: str, target: str) -> bool:
    """Whether placing the file ``target`` in the file ``key`` would make a file place itself: ``target`` is ``key``,
    or already places it at any depth (by ``m_users``; before that index is read only the file itself is known)."""
    target = target.lower()
    if target == key.lower():
        return True
    seen, todo = {key.lower()}, [key]
    while todo:
        for user, _name in files.m_users.get(todo.pop(), ()):
            if user.lower() == target:
                return True
            if user.lower() not in seen:
                seen.add(user.lower())
                todo.append(user)
    return False


def widget_types(files) -> dict[str, str]:
    """The widget type each file declares, by file key (from the same index: a type's users carry no instance name)."""
    out = {}
    for key, users in files.m_users.items():
        if key in files.m_entries:
            continue
        for user, name in users:
            if not name:
                out[user] = key
    return out


def file_entries(
    files, library: widget_library.CLibrary | None, ours: Mapping[str, SManifest] | None = None
) -> list[SEntry]:
    """Every widget file of the game and the project, by title; the files of ``ours`` (the catalogue's manifests by
    GUID) are layer L3 and carry what they add."""
    scenes, types = scenes_using(files), widget_types(files)
    out = []
    for entry in files.of_kind("WI"):
        title, shown = files.title(entry.key), scenes.get(entry.key, ())
        kind = types.get(entry.key, "")
        item = library.m_items.get(kind) if library is not None and kind else None
        type_name = item.name if item is not None else kind
        words = " ".join((title, entry.key, type_name, *shown)).lower()
        layer = layers.GAME if library is None else layers.layer_of(entry.key, library, files.m_entries.__contains__)
        item = (ours or {}).get(entry.key)
        if item is not None:
            layer, type_name = layers.OURS, "\n".join(part for part in (type_name, item.adds, _seed_note(item)) if part)
        out.append(SEntry(FILE, entry.key, title, type_name, shown, entry.key in files.m_extra, words, layer))
    return sorted(out, key=lambda found: (found.title.lower(), found.which))


def _seed_note(item: SManifest) -> str:
    return tr("ui.item_seed_note") if item.is_seed else ""


def basic_entries() -> list[SEntry]:
    """The four basic kinds; each is added as a copy of an instance the game ships (``uidoc.prototype_key``)."""
    return [SEntry(INSTANCE, kind, kind.title(), words=kind) for kind, _what in BASIC_KINDS]


def library_entries(library: widget_library.CLibrary | None) -> list[SEntry]:
    """The Widget Library's items by kind, folder and name, each with its description and its properties'."""
    out = []
    for kind in widget_library.KINDS.values():
        for item in library.of_kind(kind) if library is not None else ():
            lines = [f"  {entry.name}: {entry.description.splitlines()[0] if entry.description else ''}"
                     for entry in item.properties]  # fmt: skip
            parents = [tr("ui.layer_chain_row", name=parent.name, layer=tr(layers.LAYER_NAMES[layers.LIBRARY]))
                       for parent in (library.chain(item.guid)[1:] if library is not None else ())]  # fmt: skip
            note = "\n".join(part for part in (item.folder, item.description, " > ".join(parents), *lines) if part)
            words = f"{item.name} {item.guid} {item.folder}".lower()
            out.append(SEntry(kind, item.guid, item.name, note, words=words, layer=layers.LIBRARY))
    return out


def entries(
    files, library: widget_library.CLibrary | None, ours: Mapping[str, SManifest] | None = None
) -> list[SEntry]:
    """Everything the Gallery offers for a game: the basic kinds, the widget files, the library's items."""
    return [*basic_entries(), *file_entries(files, library, ours), *library_entries(library)]


def groups(found: list[SEntry], recent: list[str]) -> list[SGroup]:
    """The groups in the order they are offered: the widget files by name, by the number of scenes that show them
    (the most first), the project's own, the ones used last (``recent``: file keys, the newest first), the basic
    kinds, then the library's kinds. An empty group is left out, the widget files never."""
    widget_files = [entry for entry in found if entry.is_file]
    by_key = {entry.which: entry for entry in widget_files}
    out = [
        SGroup(FILES, tuple(widget_files)),
        SGroup(BY_USE, tuple(sorted(widget_files, key=lambda entry: (-len(entry.scenes), entry.title.lower())))),
        SGroup(PROJECT, tuple(entry for entry in widget_files if entry.is_project)),
        SGroup(OURS, tuple(entry for entry in widget_files if entry.layer == layers.OURS)),
        SGroup(RECENT, tuple(by_key[key] for key in recent if key in by_key)),
        SGroup(BASIC, tuple(entry for entry in found if entry.what == INSTANCE)),
    ]
    out += [SGroup(kind, tuple(entry for entry in found if entry.what == kind))
            for kind in widget_library.KINDS.values()]  # fmt: skip
    return [group for group in out if group.entries or group.key == FILES]


def search(found, text: str) -> list[SEntry]:
    """The entries whose name, GUID, widget type or using scenes hold every word of ``text``."""
    words = text.lower().split()
    return [entry for entry in found if all(word in (entry.words or entry.title.lower()) for word in words)]


def used_last(recent: list[str], key: str, limit: int) -> list[str]:
    """``recent`` with ``key`` as its newest, at most ``limit`` long."""
    return [key, *(other for other in recent if other != key)][:limit]


def instance_name(files, key: str) -> str:
    """The name a new container that places the file ``key`` gets: the name most instances of the game that place
    it carry (the first by the alphabet among equals), "" where no instance names it."""
    counts: dict[str, int] = {}
    for _user, name in files.m_users.get(key, ()):
        if name:
            counts[name] = counts.get(name, 0) + 1
    return min(counts, key=lambda name: (-counts[name], name)) if counts else ""
