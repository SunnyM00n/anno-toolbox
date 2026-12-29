"""What the Gallery shows, without Qt: a tile's tool tip, the layer filter, and the group header's words.

``visible`` is the one answer to "which entries does the panel show": the picked group, the layer filter and the search.
``tip_of`` and ``group_title`` are the texts. The panel (``uiedit.gallery``) only draws them.
docs/apps/ui-editor.md, "The Gallery".
"""

from __future__ import annotations

from ..infra.i18n import tr, trn
from . import galleryentries as entries_of
from . import layers
from .galleryentries import SEntry

SCENES_SHOWN = 12  # [I] how many using scenes a tile's tool tip names before it says how many more
ALL_LAYERS = ""  # the filter's "no filter"
FILTER_CHOICES = (ALL_LAYERS, layers.LIBRARY, layers.GAME, layers.OURS)


def layer_label(layer: str) -> str:
    """A layer's word, "" for an entry that belongs to none."""
    return tr(layers.LAYER_NAMES[layer]) if layer in layers.LAYER_NAMES else ""


def by_layer(found: list[SEntry] | tuple[SEntry, ...], layer: str) -> list[SEntry]:
    """The entries of one layer; ``ALL_LAYERS`` keeps every entry, a basic kind included."""
    return [entry for entry in found if not layer or entry.layer == layer]


def visible(found: list[SEntry], recent: list[str], group_key: str | None, layer: str, text: str) -> list[SEntry]:
    """The entries of the group ``group_key`` that the layer filter and the search keep, in the group's order."""
    groups = {group.key: group for group in entries_of.groups(found, recent)}
    group = groups.get(group_key or "")
    return entries_of.search(by_layer(group.entries, layer), text) if group is not None else []


def group_title(group: entries_of.SGroup) -> str:
    """A group's header: its name and the number of its entries; a group whose entries all lie in one layer says
    which when it is the library's (the kinds of the Widget Library)."""
    title = tr(entries_of.GROUP_TITLES[group.key], n=len(group.entries))
    found = {entry.layer for entry in group.entries}
    if found == {layers.LIBRARY}:
        return f"{title} · {layer_label(layers.LIBRARY)}"
    return title


def tip_of(entry: SEntry, sources: dict[str, str] | None = None) -> str:
    """A tile's tool tip: a widget file's GUID, widget type and the scenes that show it; a basic kind's meaning and
    where its copy comes from (``sources``: the game's file per kind, once it is looked up); a library item's
    description. The first line of a file's or an item's tip names its layer."""
    if entry.what == entries_of.INSTANCE:
        what = dict(entries_of.BASIC_KINDS)[entry.which]
        source = (sources or {}).get(entry.which)
        named = tr("ui.gallery_basic_source", file=source) if source else ""
        return "\n".join(part for part in (tr(what), tr("ui.gallery_basic_tip"), named) if part)
    chip = tr("ui.layer_tip", layer=layer_label(entry.layer)) if entry.layer in layers.LAYER_NAMES else ""
    if not entry.is_file:
        return "\n".join(part for part in (chip, entry.note) if part)
    scenes = list(entry.scenes[:SCENES_SHOWN])
    if len(entry.scenes) > SCENES_SHOWN:
        scenes.append(tr("ui.gallery_more", n=len(entry.scenes) - SCENES_SHOWN))
    used = trn("ui.gallery_used_scenes", len(entry.scenes))
    return "\n".join(part for part in (entry.title, entry.which, chip, entry.note, used, ", ".join(scenes)) if part)


def tile_title(entry: SEntry) -> str:
    """The words under a tile: a library item has no picture, so its layer's chip goes before its name."""
    return f"[{entry.layer}] {entry.title}" if entry.layer == layers.LIBRARY else entry.title
