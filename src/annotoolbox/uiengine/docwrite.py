"""A transfer document written as Phoenix files: one scene's widget file and the image assets its pictures need.

``write_scene(files, doc, options)`` takes the first scene of an ``SUiDoc`` whose nodes are ready for the target
(``docs/ui/source-layers.md``, "Writing a transfer document" gives the vocabulary), builds the widget file through
``CUiDoc`` (every instance a copy of one the game ships) and gives the files to write, the pictures they name and
what the write could not carry. Nodes are placed flat; no bindings, states or animations are written.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field

from ..formats import phoenix, phoenixedit, phoenixfields, phoenixwrite
from ..uimodel.records import SNode, SProperty, SUiDoc
from . import elements, provenance
from .uidoc import CUiDoc, empty_widget_file

WRAP = 1  # a label's HorizontalOverflow Wrap (docs/ui/117/layout.md "Labels"; the prototype's 5 draws past its plane)
WHITE = (255, 255, 255)
NAMESPACE = "uiengine/docwrite/"


@dataclass(frozen=True)
class SWriteOptions:
    """How a transfer document is written: ``reference_scale`` takes the source's reference pixels to 117's 1080p
    pixels (a 1920 x 1080 source: 1), ``base_font_px`` is the size, in 1080p pixels, of the text style the game's label
    carries (a label's ``Scale`` gives its own size), ``picture_path`` the ``ImageId`` of a picture by its key."""

    reference_scale: float = 1.0
    base_font_px: float = 24.0
    picture_path: Callable[[str], str] = lambda key: f"data/ui/converted/{key}.png"
    file_guid: str = ""  # the widget file's GUID; "" derives it from the scene's name


@dataclass(frozen=True)
class SPictureNeed:
    """A picture a written image asset names: the source's key, the asset's GUID and ``ImageId`` and its size in
    1080p pixels. The texture itself is the caller's."""

    key: str
    guid: str
    image_id: str
    size_px: tuple[float, float]


@dataclass
class SWritten:
    """What a write made: the files (mod path -> bytes), the pictures they need and what it could not carry."""

    files: dict[str, bytes] = field(default_factory=dict)
    pictures: list[SPictureNeed] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    scene: str = ""  # the widget file's GUID
    links: list[provenance.SLink] = field(default_factory=list)  # each instance and the source node it came from


def _guid(seed: str, *parts: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, NAMESPACE + "/".join((seed, *parts))))


class _CValues:
    """One node's properties by key, read as the types the writer needs."""

    def __init__(self, properties: tuple[SProperty, ...]) -> None:
        self.m_found = {prop.key: prop.value for prop in properties}

    def number(self, key: str, default: float = 0.0) -> float:
        value = self.m_found.get(key, default)
        return float(value) if isinstance(value, (int, float)) else default

    def pair(self, key: str) -> tuple[float, float]:
        value = self.m_found.get(key)
        if isinstance(value, (tuple, list)) and len(value) == 2:
            return float(value[0]), float(value[1])
        return 0.0, 0.0

    def tint(self) -> tuple[int, int, int]:
        value = self.m_found.get("Tint")
        if isinstance(value, (tuple, list)) and len(value) == 3:
            return int(value[0]), int(value[1]), int(value[2])
        return WHITE

    def text(self, key: str) -> str:
        return str(self.m_found.get(key, ""))

    def flag(self, key: str, default: bool = False) -> bool:
        return bool(self.m_found.get(key, default))


def _flat(root: SNode):
    for child in root.children:
        yield child
        yield from _flat(child)


def _set_look(node: dict, values: _CValues) -> None:
    if values.number("Alpha", 1.0) != 1.0:
        phoenixfields.set_value(node, "AlphaTint", values.number("Alpha", 1.0))
    if values.tint() != WHITE:
        phoenixfields.set_color(node, "ColorTint", values.tint())
    phoenixfields.set_value(node, "Visible", values.flag("Visible", True))


class CSceneWriter:
    """One scene being written: the document, the assets made so far and the notes."""

    def __init__(self, files, doc: SUiDoc, options: SWriteOptions) -> None:
        self.m_doc, self.m_options = doc, options
        self.m_seed = options.file_guid or _guid("scene", doc.scenes[0].name)
        self.m_written = SWritten(scene=self.m_seed)
        self.m_target = CUiDoc(files, self.m_seed, empty_widget_file(files, self.m_seed))
        self.m_assets: dict[tuple[str, tuple[float, float]], str] = {}
        self.m_resources = {resource.key for resource in doc.resources}

    def _px(self, value: float) -> float:
        return round(value * self.m_options.reference_scale, 3)

    def _asset(self, key: str, size_px: tuple[float, float]) -> str:
        """The GUID of the image asset of a picture at a size (made once)."""
        found = self.m_assets.get((key, size_px))
        if found is None:
            found = _guid(self.m_seed, "image", key, f"{size_px[0]}x{size_px[1]}")
            image_id = self.m_options.picture_path(f"{key}_{round(size_px[0])}x{round(size_px[1])}")
            target = self.m_target
            asset = phoenixedit.image_asset(target.m_schema, found, image_id, size_px, versions=target.versions())
            self.m_written.files[phoenix.GENERATED + found] = phoenixwrite.write_file(
                target.m_schema, "IM", asset, target.versions()
            )
            self.m_written.pictures.append(SPictureNeed(key, found, image_id, size_px))
            self.m_assets[(key, size_px)] = found
        return found

    def _image(self, node: SNode, values: _CValues) -> dict | None:
        key = values.text("Picture")
        if key not in self.m_resources:
            self.m_written.notes.append(f"{node.name}: no picture {key!r}: left out")
            return None
        width, height = (self._px(part) for part in values.pair("Size"))
        if min(width, height) <= 0:
            return None
        instance = self.m_target.new_instance("image", node.name)
        phoenixedit.set_ref(instance, "Image", phoenixedit.IMAGE_ASSET, self._asset(key, (width, height)))
        return instance

    def _label(self, node: SNode, values: _CValues) -> dict:
        options = self.m_options
        instance = self.m_target.new_instance("label", node.name)
        factor = self._px(values.number("FontPx", options.base_font_px)) / options.base_font_px
        width, height = (self._px(part) / factor for part in values.pair("Size"))
        phoenixfields.set_value(instance, "Text", values.text("Text"))
        phoenixfields.set_value(instance, "Scale", (factor, factor, 1.0))
        phoenixfields.set_value(instance, "TextPlane", (width, height))
        phoenixfields.set_value(instance, "AlignmentX", int(values.number("AlignX")))
        phoenixfields.set_value(instance, "AlignmentY", int(values.number("AlignY")))
        if values.flag("Wrap"):
            phoenixfields.set_value(instance, "HorizontalOverflow", WRAP)
        return instance

    def write(self) -> SWritten:
        """Every node of the first scene as an instance of the file; the file and the assets are in ``written``."""
        top = elements.tree(self.m_target.m_root)
        for node in _flat(self.m_doc.scenes[0].root):
            values = _CValues(self.m_doc.properties.get(node.id, ()))
            if node.source_class == "image":
                instance = self._image(node, values)
            elif node.source_class == "label":
                instance = self._label(node, values)
            else:
                if not node.children:  # a holder's parts are placed flat; an empty one is a loss
                    self.m_written.notes.append(f"{node.name}: a {node.source_class} with nothing to write")
                continue
            if instance is None:
                continue
            x, y = (self._px(part) for part in values.pair("Position"))
            phoenixfields.set_value(instance, "Position", (x, y, 0.0))
            _set_look(instance, values)
            self.m_target.add_instance(top, instance, node.name)
            link = provenance.link_of(node.name, node.provenance)
            if link is not None:
                self.m_written.links.append(link)
        self.m_written.files[phoenix.GENERATED + self.m_seed] = self.m_target.to_bytes()
        return self.m_written


def write_scene(files, doc: SUiDoc, options: SWriteOptions | None = None) -> SWritten:
    """The first scene of ``doc`` as Phoenix files; ``files`` is the game's ``uifiles.CUiFiles`` (its prototypes and
    layout versions)."""
    if not doc.scenes:
        raise ValueError("the document has no scene to write")
    return CSceneWriter(files, doc, options or SWriteOptions()).write()
