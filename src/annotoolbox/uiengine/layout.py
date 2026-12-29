"""Every widget of a template placed in the reference space and turned into draw items, with the template's
bindings evaluated over the sample values, so the preview draws what the game would show for them.

``place(key, root, ctx)`` is the entry: a ``SFrame`` of ``SDrawItem`` (pictures, texts, videos, empty boxes) and the
box of each element of the open file. The rules are docs/ui/117/layout.md (anchor, pivot, scale as size, the cancel
modes, the size of a container, stacks, labels) and clipping-and-masks.md; what is inferred is marked there.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from types import SimpleNamespace

from ..formats import phoenixedit, phoenixfields
from ..infra.i18n import tr
from ..uicore.drawlist import SBox, SClip, SDrawItem, SFrame, SGhost
from ..uicore.matrices import (
    IDENTITY,
    Matrix,
    apply,
    bounds,
    invert,
    mul,
    own_scale,
    rotate,
    scale,
    translate,
    union_size,
)
from . import (
    arrange,
    bindings,
    effects,
    elements,
    gamedata,
    instancevalues,
    labels,
    listlayout,
    loaders,
    measured,
    picturesizing,
    playstate,
    positions,
)
from .arrange import vector
from .layoutcontext import CContext
from .layoutrules import (
    blend_of,
    cancel,
    draw_order,
    drawn_alpha,
    drawn_tint,
    follow_scale,
    info_tips,
    is_intersecting,
    is_mask_widget,
    is_size,
    is_undrawn,
    joined,
    mask_mode_of,
    nine_slice,
    paint_key,
    picture_ref,
    read_effects,
    scalar,
    settled,
    unslice,
    uv_part,
    zindex_of,
)
from .layouttypes import SChild, SListed, SListFile, SPaint, STemplateRun
from .listplacing import CListPlacing
from .measured import listrules
from .memo import MISS
from .scope import CScope
from .scopeinfo import SRootInfo, component_default, root_info
from .scopevalues import (
    DISPLAYED,
    SIZE,
    SGameObjectRef,
    SListSlot,
    canon,
    inputs_key,
    inputs_of,
)

__all__ = ["SBox", "SChild", "SClip", "CContext", "SDrawItem", "SFrame", "SListed", "SPaint", "CPlacer", "STemplateRun",
           "apply", "bounds", "cancel", "draw_order", "invert", "mul", "own_scale", "place", "translate",
           "union_size", "vector", "IDENTITY", "Matrix"]  # fmt: skip

MAX_DEPTH = 32  # files inside files: 117's scenes nest up to 24 (statisticsscene); cycles are cut by themselves
PPP = "c7b1e237"  # ProportionalPivotPoint, by the first part of its GUID
PPP_VALUE = 1965950531  # its own property (the Widget Library)
SIZE_OVERRIDE, OVERRIDE_SIZE = "72b40010", 0x76C0BADC  # SizeOverride: the size a widget reports
FIXED_SIZE = "072d960f"  # a template that keeps its ReferenceSize as its size (inferred: layout.md "ConsiderSize")
VIDEO_SIZE = (160.0, 160.0)  # the Resolution every video asset of 117 stores (layout.md "Scale is the size")
MASK_KINDS = ("image", "shape")
REPLACE = 3  # placings of one frame at most: a value seeded or made up late drops what read it before
EFFECTED = ("image", "container", "group")  # the kinds whose effects the preview reads
VISIBLE, IMAGE_ID = phoenixedit.BUILTIN["Visible"], phoenixedit.BUILTIN["DynamicImageId"]
SCALE, CONSIDER_SIZE = phoenixedit.BUILTIN["Scale"], phoenixedit.BUILTIN["ConsiderSize"]
DISPLAYED_TEXT, DISPLAYED_SIZE = DISPLAYED  # a label's text as laid out (``CPlacer.displayed``)


class CPlacer(CListPlacing):
    """Walks the open file and the templates its containers place, writing draw items into a frame."""

    def __init__(self, ctx: CContext, frame: SFrame) -> None:
        self.m_ctx, self.m_frame = ctx, frame
        self.m_stack: list[str] = []
        self.m_parent_scale = (1.0, 1.0)  # the own scale of the widget whose children are being placed
        self.m_filled: dict[str, dict] = {}  # what the game fills in a list's item being placed, by instance GUID
        # the placing instances down to the file (``STemplateRun.trail``; None: measured)
        self.m_trail: tuple | None = ()
        self.m_found: dict[tuple, dict] = {}  # the outputs this placing converted (``positions``)
        self.m_placing = ""  # the baseline's key of the container placing the file (``baseline.CBaseline.entry``)

    # sizes

    def natural_size(self, element: elements.SElement, overrides: dict, scope_inputs: dict,
                     owner: str | None = None) -> tuple[float, float]:  # fmt: skip
        """An element's size before its scale; ``owner``: a container's instance (a list's elements are its)."""
        node = element.node
        size_px = overrides.get((SIZE,))
        if is_size(size_px):
            return float(size_px[0]), float(size_px[1])
        if element.kind == "image":
            image = self.m_ctx.root(phoenixfields.get(node, "Image"))
            return tuple(phoenixfields.get(image, "Size", (64.0, 64.0))) if image is not None else (64.0, 64.0)
        if element.kind == "label":
            return labels.label(self.m_ctx, node, overrides, self)[2]
        if element.kind == "video":  # its asset's Resolution, not the frames' size (layout.md "Scale is the size")
            video = self.m_ctx.root(phoenixfields.get(node, "Video"))
            return tuple(phoenixfields.get(video, "Resolution", VIDEO_SIZE)) if video is not None else VIDEO_SIZE
        if element.kind == "container":
            root = self.m_ctx.root(element.template)
            return (
                self.template_size(root, element.template or "", scope_inputs, owner)
                if root is not None
                else (0.0, 0.0)
            )
        return (0.0, 0.0)

    def template_size(self, root: dict, key: str, inputs: dict, owner: str | None = None) -> tuple[float, float]:
        reference_size = tuple(phoenixfields.get(root, "ReferenceSize", (1920.0, 1080.0)))
        if phoenixfields.get(root, FIXED_SIZE):
            return reference_size
        return self.measure(key, root, inputs, owner)[0]

    def picture_items(self, key: str, root: dict, inputs: dict, matrix: Matrix, paint: SPaint, owner) -> list:
        """The draw items of a widget file placed at ``matrix`` for a picture inside a label's text."""
        if key in self.m_stack or len(self.m_stack) >= MAX_DEPTH:
            return []
        frame = SFrame(self.m_frame.size)
        # no trail, as in ``measure``: a picture in a text is not the open file's own placing (``positions``)
        run = STemplateRun(stack=tuple(self.m_stack), owner=owner, paint=paint, scale=own_scale(matrix), trail=None)
        CPlacer(self.m_ctx, frame)._template(key, root, matrix, inputs, run)
        return frame.items

    def measure(self, key: str, root: dict, inputs: dict,
                owner: str | None = None) -> tuple[tuple[float, float], dict[int, object]]:  # fmt: skip
        """A widget file placed with ``inputs``: the union of what counts for its size, and its own properties'
        values after its bindings (what a binding of the file that places it can read). A list is measured with the
        elements of the instance ``owner``, as it is drawn."""
        return self._measured(key, root, inputs, owner)[:2]

    def start_of(self, key: str, root: dict, inputs: dict, owner: str | None = None) -> tuple[float, float]:
        """Where a widget file's measured box starts from its origin: the smallest corner of what counts, before or
        after the origin (the options tab's content stands above it: layout.md "ConsiderSize and the size of a
        container")."""
        if phoenixfields.get(root, FIXED_SIZE):
            return (0.0, 0.0)
        return self._measured(key, root, inputs, owner)[2]

    def _measured(self, key: str, root: dict, inputs: dict, owner: str | None = None) -> tuple:
        """``measure`` with ``start_of``: (size, own values, start)."""
        reference_size = tuple(phoenixfields.get(root, "ReferenceSize", (1920.0, 1080.0)))
        if self._cut(key):
            return reference_size, {}, (0.0, 0.0)
        owner = owner if listlayout.list_kind(self.m_ctx, root) is not None else None  # only a list's size is its own

        def make():
            sub_frame = SFrame(reference_size)
            run = STemplateRun(True, self.m_stack, data_owner=owner, trail=None)
            scope = CPlacer(self.m_ctx, sub_frame)._template(key, root, IDENTITY, inputs, run)
            # a hidden child that counts stays in the measure (layout.md "ConsiderSize and the size of a container")
            boxes = [bounds(box.matrix, *box.size) for box in sub_frame.boxes.values() if box.is_counted]
            if not boxes:
                return (0.0, 0.0), scope.computed(), (0.0, 0.0)
            # the union from its smallest corner, not from the origin (layout.md "ConsiderSize and the size ...")
            start = _box_start(boxes)
            size_px = (max(box[2] for box in boxes) - start[0], max(box[3] for box in boxes) - start[1])
            return size_px, scope.computed(), start  # a list's copies each keep a box (``_template``)

        # the open file names the sample keys; a file that reads its own size while it is measured gets the reference
        cache_key = (
            "size",
            id(root),
            key,
            inputs_key(self.m_ctx.m_samples, inputs),
            tuple(self.m_stack[:1]),
            self._elements(owner, inputs),
        )
        return self._kept(cache_key, root, make, provisional=(reference_size, {}, (0.0, 0.0)))

    def _elements(self, owner: str | None, inputs: dict) -> tuple | None:
        """A list instance's elements as a part of what is kept: two lists whose elements hold no given value measure
        alike (``canon``)."""
        if owner is None:
            return None
        count = listlayout.element_count(self.m_ctx.m_samples, owner, inputs)
        return tuple(
            canon(self.m_ctx.m_samples, SGameObjectRef(listlayout.element_key(owner, i))) for i in range(count)
        )

    def _cut(self, key: str) -> bool:
        """Whether placing ``key`` here is cut short: it places itself (a file already being placed above) or the
        files are nested too deep. What is computed inside that file's placing then depends on where it was asked
        from: it is kept by its key and the stack of files (``Memo.cut``, ``_kept``)."""
        if key in self.m_stack:
            self.m_ctx.m_memo.cut(key)
            return True
        if len(self.m_stack) >= MAX_DEPTH:
            self.m_ctx.m_memo.cut(None)
            return True
        return False

    def _kept(self, cache_key: tuple, root: dict, make, provisional=MISS):
        """``make()`` once per ``mk`` while nothing it read changes (``memo``); a result holding a cut, once per
        ``mk`` and stack of files (what takes it holds the cut too: it reads the cut's token)."""
        memo, here = self.m_ctx.m_memo, tuple(self.m_stack)
        hit = memo.get(cache_key)
        if hit is MISS:
            hit = memo.get((cache_key, here))
        return memo.compute(cache_key, id(root), make, provisional, here) if hit is MISS else hit

    def own(self, element: elements.SElement, scope: CScope, is_self_written: bool = True) -> dict:
        """An instance's values (``instancevalues.values``)."""
        return instancevalues.values(self, element, scope, is_self_written)

    def size_of(self, node: dict, scope: CScope) -> tuple[float, float]:
        """The size a binding reads from an instance of ``scope``'s template (``scope.IHost``): its box times its
        ``Scale``, as the game reports ``Size`` for every kind (layout.md "Scale is the size")."""
        element = scope.m_by_node.get(id(node))
        if element is None:
            return (0.0, 0.0)
        overrides = self.own(element, scope)
        if is_size(overrides.get((SIZE,))):  # a given size is read back as given
            return float(overrides[(SIZE,)][0]), float(overrides[(SIZE,)][1])
        if element.kind == "group":
            size_px = self.group_size(
                element, scope, tuple(phoenixfields.get(scope.m_root, "ReferenceSize", (1920.0, 1080.0)))
            )
        else:
            size_px = self.natural_size(element, overrides, inputs_of(overrides, node), f"{scope.m_key}:{element.guid}")
        scale_x, scale_y = vector(self.drawn_scale(node, overrides), (1.0, 1.0))
        return (size_px[0] * scale_x, size_px[1] * scale_y)

    def drawn_scale(self, node: dict, overrides: dict):
        """The ``Scale`` an instance is drawn with: in the design view a scale of 0 a binding gives (an animation's
        start) stays as stored, as ``_child`` keeps it."""
        value = overrides.get((SCALE,))
        if value is None or (
            self.m_ctx.m_is_design_view
            and isinstance(value, (tuple, list))
            and any(isinstance(component, (int, float)) and abs(component) < 1e-6 for component in value[:2])
        ):
            return phoenixfields.get(node, "Scale")
        return value

    def outputs(self, node: dict, scope: CScope) -> dict[int, object]:
        """The own property values of the widget file an instance places, given what the instance passes in."""
        placed = self.placed_scope(node, scope)
        return placed.computed() if placed is not None else {}

    def places(self, node: dict, scope: CScope) -> bool:
        """Whether an instance of ``scope``'s file is placed at all: a loader places only its chosen children (what
        the others would write into a shared object never happens)."""
        kind = loaders.loader_kind(self.m_ctx, scope.m_root)
        element = scope.m_by_node.get(id(node))
        if kind is None or element is None or len(element.path()) < 2:
            return True
        top = root_info(self.m_ctx, scope.m_root).top
        return element.path()[1] in loaders.chosen(kind, top.children, scope.m_inputs, self.m_ctx.m_is_design_view,
                                                  self._picker(scope.m_root, scope.m_inputs))  # fmt: skip

    def _picker(self, root: dict, inputs: dict) -> Callable:
        """What picks an object loader's child (``loaders.chosen``): the class of the game object it is given."""
        given = inputs.get(gamedata.CURRENT_OBJECT)
        return lambda children: gamedata.object_child(self.m_ctx, root, given, children)

    def displayed(self, node: dict, scope: CScope) -> dict[int, object]:
        """A label's ``DisplayedText`` and ``DisplayedSize`` (the shown text's size after its scale), as its
        bindings leave it (layout.md "Labels"); {} for any other instance."""
        element = scope.m_by_node.get(id(node))
        if element is None or element.kind != "label":
            return {}
        overrides = self.own(element, scope)
        text, style, _ = labels.label(self.m_ctx, node, overrides, self)
        scale_x, scale_y = vector(overrides.get((SCALE,), phoenixfields.get(node, "Scale")), (1.0, 1.0))
        return {DISPLAYED_TEXT: text, DISPLAYED_SIZE: (style.shown[0] * scale_x, style.shown[1] * scale_y)}

    def placed_scope(self, node: dict, scope: CScope) -> CScope | None:
        """The bindings of the widget file an instance places, evaluated with what the instance passes in (None for
        any other instance)."""
        element = scope.m_by_node.get(id(node))
        if element is None or element.kind != "container" or not element.template:
            return None
        root = self.m_ctx.root(element.template)
        if root is None:
            return None
        overrides = self.own(element, scope, is_self_written=False)
        key, inputs = element.template, inputs_of(overrides, node)
        if self._cut(key):
            return None
        # the file's bindings alone, not its whole placing: what the measure of its size would evaluate first
        sub_placer = CPlacer(self.m_ctx, SFrame(self.m_frame.size))
        sub_placer.m_stack = [*self.m_stack, key]
        index = scope.m_slot.index if scope.m_slot is not None else None
        sub_placer.m_trail = None if self.m_trail is None else (*self.m_trail, (element.guid, index))
        inputs = self.m_ctx.m_positions.given(self.m_ctx.m_memo, sub_placer.m_trail, inputs)
        sub_placer._seed(key, root)
        owner = f"{self.m_stack[0]}:{key}" if self.m_stack else key
        # as it is placed
        listed = sub_placer._list(
            SListFile(key, root, inputs, owner, bool(self.m_stack)), f"{scope.m_key}:{element.guid}"
        )
        return listed.scope if listed else sub_placer.scope(key, root, inputs, owner, is_kept=bool(self.m_stack))

    def group_size(
        self, element: elements.SElement, scope: CScope, parent_size: tuple[float, float]
    ) -> tuple[float, float]:
        """The size of the union of the rectangles of a group's children that count for its size."""
        return self.group_extent(element, scope, parent_size)[0]

    def group_extent(self, element: elements.SElement, scope: CScope, parent_size: tuple[float, float]) -> tuple:
        """A group's size and where its box starts from its origin: the box a stack or a background layout sets
        (``arrange.arrange``), else the union of its children with ``ConsiderSize``."""
        sub_placer = CPlacer(self.m_ctx, SFrame(parent_size))
        sub_placer.m_stack, sub_placer.m_trail = self.m_stack, self.m_trail
        rule = self.group_rule(element, scope)
        fixed = sub_placer._children(element, scope, IDENTITY, parent_size, None, True, SPaint(), rule)
        if fixed is not None:
            return (fixed[2] - fixed[0], fixed[3] - fixed[1]), (fixed[0], fixed[1])
        kids = [sub_placer.m_frame.boxes.get(id(k.node)) for k in element.children]
        rects = [bounds(box.matrix, *box.size) for box in kids if box is not None and box.is_counted]
        return union_size(rects), _box_start(rects) if rects else (0.0, 0.0)

    def group_rule(self, element: elements.SElement, scope: CScope) -> arrange.SRule | None:
        """The stack and background rule of a group instance, None without either component."""
        overrides = self.own(element, scope)
        return arrange.read_rule(arrange.components(element.node), overrides)

    # placing

    def local(
        self,
        element,
        overrides,
        size_px,
        parent_size,
        pivot_fraction=None,
        ancestors=(1.0, 1.0),
        stretch=None,
        start=(0.0, 0.0),
    ) -> Matrix:
        """``start``: where a container's box starts (``start_of``); a proportional pivot is a point of that box (the
        main menu's portrait: its box from -170, its pivot (0, 0) there, *game* ``20261116-235858-129``)."""
        node = element.node

        def value_of(name, default):  # the built-in property and the stored field share the name
            value = overrides.get((phoenixedit.BUILTIN[name],))
            value = value if value is not None else phoenixfields.get(node, name, default)
            return vector(value, default) if isinstance(default, tuple) else value

        position = value_of("Position", (0.0, 0.0, 0.0))
        pivot = value_of("PivotPoint", (0.0, 0.0, 0.0))
        if pivot_fraction is not None:
            fraction_x, fraction_y = vector(pivot_fraction, (0.0, 0.0))
            pivot = (start[0] + fraction_x * size_px[0], start[1] + fraction_y * size_px[1])
        scale_vector = value_of("Scale", (1.0, 1.0, 1.0))
        if stretch is not None:  # a picture given a size is scaled to it, its pivot (in picture units) with it
            scale_vector = (*stretch, 1.0)
        elif is_size(overrides.get((SIZE,))) and (SCALE,) not in overrides:  # a bound size is the size itself
            scale_vector = (1.0, 1.0, 1.0)
        modes = phoenixfields.anchor_fields(node)  # 117's own, or what the History Editions' anchor constraints say
        position, scale_vector = cancel(modes, position, scale_vector, ancestors, self.m_parent_scale)
        angle_deg = scalar(value_of("RotationAngle", 0.0), 0.0)
        anchor = modes["AnchorPoint"]
        anchor_x, anchor_y = (anchor % 3) / 2, (anchor // 3) / 2
        matrix = translate(
            parent_size[0] * anchor_x + float(position[0]), parent_size[1] * anchor_y + float(position[1])
        )
        matrix = mul(matrix, rotate(angle_deg))
        matrix = mul(matrix, scale(float(scale_vector[0]), float(scale_vector[1])))
        return mul(matrix, translate(-float(pivot[0]), -float(pivot[1])))

    def _template(self, key, root, matrix, inputs, run: STemplateRun | None = None) -> CScope:
        run = run or STemplateRun()
        measure_only, owner, data_owner = run.is_measure_only, run.owner, run.data_owner
        paint = run.paint or SPaint()
        self.m_stack, self.m_parent_scale, self.m_trail = [*run.stack, key], run.scale, run.trail
        self.m_placing = run.placing
        file_info = self._seed(key, root)
        inputs = self.m_ctx.m_positions.given(self.m_ctx.m_memo, self.m_trail, inputs)
        owner_key = key if not run.stack else f"{run.stack[0]}:{key}"
        listed = self._list(SListFile(key, root, inputs, owner_key, bool(run.stack)), data_owner)
        scope = listed.scope if listed else self.scope(key, root, inputs, owner_key, is_kept=bool(run.stack))
        self.m_frame.notes.extend(note for note in scope.m_notes if note not in self.m_frame.notes)
        size_px = tuple(phoenixfields.get(root, "ReferenceSize", (1920.0, 1080.0)))
        top = file_info.top
        loader = loaders.loader_kind(self.m_ctx, root)
        if loader is not None:  # a loader instantiates one of its children
            is_design = self.m_ctx.m_is_design_view and self.m_ctx.m_play is None and not measure_only
            if is_design and loaders.is_set_at_run_time(loader, top.children, inputs):
                self._outline_loader(root, matrix, run)
            top = SimpleNamespace(children=loaders.chosen(loader, top.children, inputs, self.m_ctx.m_is_design_view,
                                                          self._picker(root, inputs)))  # fmt: skip
        if not measure_only:  # the file's own components, in a list file too
            positions.collect(self, scope, None, root, positions.SPlace(matrix))
        if listed is None:
            self._children(top, scope, matrix, size_px, owner, measure_only, paint)
            return scope
        kind, item, inputs = listed.kind, listed.item, listed.inputs
        settings = settled(scope, inputs)
        made = listrules.made_count(settings, listed.count) if kind == "grid" else 1  # a scrolled grid's window
        copies = [scope] + [self.scope(key, root, inputs, owner_key, SListSlot(SGameObjectRef(listed.element(i)), i, item.guid, listed.given),
                                       bool(run.stack)) for i in range(1, made)]  # fmt: skip
        if kind == "grid":  # each item packed by its own size (``listrules.grid_offsets``)
            offsets = listrules.grid_offsets(
                {**listlayout.declared_counts(self.m_ctx, root), **settings},
                [self._item_size(item, copy, i) for i, copy in enumerate(copies[:made])],
            )
        else:
            offsets = listrules.offsets(kind, settings, listed.count, self.size_of(item.node, scope))
        if not offsets and not measure_only and self.m_ctx.m_is_design_view and self.m_ctx.m_play is None:
            self._ghost(item, scope, matrix, size_px, owner)
        radial = kind in listlayout.RADIAL
        sectors = listrules.sectors(kind, settings, listed.count, run.groups) if radial else None
        for i, (offset_x, offset_y) in enumerate(offsets):
            slot = SListSlot(SGameObjectRef(listed.element(i)), i, item.guid, listed.given)
            copy = copies[i] if i < len(copies) else self.scope(key, root, inputs, owner_key, slot, bool(run.stack))
            if sectors is not None:  # a wheel's item stands at its arc point, its stored place is the editor's
                self._sector(item, copy, sectors[i])
                offset_x = offset_y = 0.0
            self._select(item, i)
            self._children(SimpleNamespace(children=[item]), copy, mul(matrix, translate(offset_x, offset_y)), size_px, owner,
                           measure_only, paint)  # fmt: skip
            box = self.m_frame.boxes.get(id(item.node))
            if box is not None:  # each copy measures; the item's own key holds the last one placed
                self.m_frame.boxes[hash((id(item.node), i))] = box
        self.m_filled.pop(item.guid or "", None)
        return scope

    def _ghost(self, item: elements.SElement, scope: CScope, matrix: Matrix, size_px, owner) -> None:
        """Note where an empty list's template would stand, for the design view's outline (``SGhost``)."""
        kid = self._child(item, scope, matrix, size_px)
        world, shown = mul(mul(matrix, kid.slot.local), translate(*kid.origin)), kid.slot.size
        root = self.m_ctx.root(item.template) if min(shown) <= 0 and item.kind == "container" else None
        if root is not None:  # a template that measures nothing (all hidden): its stored size, so it can be picked
            shown = tuple(phoenixfields.get(root, "ReferenceSize", shown))
        self.m_frame.ghosts.append(
            SGhost(matrix, size_px, world, shown, owner if owner is not None else id(item.node), item.name)
        )

    def _outline_loader(self, root: dict, matrix: Matrix, run: STemplateRun) -> None:
        """Report a loader whose value is set at run time (``SGhost``): its box as placed, else the loader file's
        stored size where what it holds measures nothing."""
        start, size_px = run.box or ((0.0, 0.0), (0.0, 0.0))
        if min(size_px) <= 0:
            start, size_px = (0.0, 0.0), tuple(phoenixfields.get(root, "ReferenceSize", (1920.0, 1080.0)))
        owner = run.owner if isinstance(run.owner, int) else id(root)  # an element's id, as the boxes' keys
        self._outline(mul(matrix, translate(*start)), size_px, owner, run.name)

    def _outline(self, world: Matrix, size_px: tuple, owner: int, name: str) -> None:
        """An outline of what is set at run time, once, where it has an area."""
        found = SGhost(world, size_px, world, size_px, owner, name, True)
        if min(size_px) > 0 and found not in self.m_frame.ghosts:
            self.m_frame.ghosts.append(found)

    def _placing_key(self, element: elements.SElement, scope: CScope) -> str:
        """The baseline's key of a container that places a file: its file's GUID and its name CRC."""
        crc, top = elements.crc_key(element), root_info(self.m_ctx, scope.m_root).top
        return f"{top.guid}/{crc[4:]}" if crc and top.guid and self.m_ctx.m_baseline is not None else ""

    def _seed(self, key: str, root: dict) -> SRootInfo:
        """The file's own preview values for its lists into the samples, as the file holds them now."""
        file_info = root_info(self.m_ctx, root)
        if file_info.seeds is None:  # the file is new or was edited
            file_info.seeds = listlayout.preview_values(file_info.top, key)
            self.m_ctx.m_samples.unseed(f"{key}:", file_info.seeds)
        for k, value in file_info.seeds.items():
            self.m_ctx.m_samples.seed(k, value)
        return file_info

    def scope(self, key: str, root: dict, inputs: dict, owner_key: str, slot: SListSlot | None = None,
              is_kept: bool = True) -> CScope:  # fmt: skip
        """The bindings of ``key`` evaluated over ``inputs``, once however many instances place it (``is_kept`` False: the
        open file, whose animation and tweens change between frames)."""
        inputs = playstate.narrow(inputs, slot)  # a list's copy gets only its own Play mode values
        if not is_kept:
            return CScope(key, root, inputs, self.m_ctx, owner_key, self, slot)

        def make():
            scope = CScope(key, root, inputs, self.m_ctx, owner_key, self, slot)
            scope.m_host = None  # evaluated: a kept scope must not hold this placing's frames
            return scope

        shared = slot and replace(slot, element=canon(self.m_ctx.m_samples, slot.element))
        return self._kept(
            ("scope", id(root), key, inputs_key(self.m_ctx.m_samples, inputs), owner_key, shared), root, make
        )

    def stretch_to(self, element, overrides: dict, inputs: dict):
        """For a picture or video whose size a binding or the instance gives: (the scale that makes the picture that
        size, the picture's own size), else None. The game's ``Size`` is the picture's size times its scale, so
        writing it gives both scale axes and moves the pivot; an axis no component write names keeps its scale
        (``instancevalues``; docs/ui/117/layout.md "Scale is the size")."""
        bound = overrides.get((SIZE,))
        if element.kind not in ("image", "video") or not is_size(bound):
            return None
        base = self.natural_size(element, {k: value for k, value in overrides.items() if k != (SIZE,)}, inputs)
        if base[0] <= 0 or base[1] <= 0:
            return None
        return (float(bound[0]) / base[0], float(bound[1]) / base[1]), tuple(base)

    def _child(self, element: elements.SElement, scope: CScope, matrix: Matrix, parent_size, is_sized: bool = True,
               is_room_needed: bool = False) -> SChild:  # fmt: skip
        """One child of a group or template, placed by its own values (the group's rule comes after); ``is_sized``
        False: a hidden child's size is not worked out (nothing it holds is drawn), unless ``is_room_needed`` and it
        counts: a stack gives it its room and a measure keeps it (layout.md "Layout components", "ConsiderSize and
        the size of a container")."""
        overrides = self.own(element, scope)
        if self.m_ctx.m_is_design_view and (element.guid, (SCALE,)) not in scope.m_by_flag:
            # a scale the game feeds at run time (an animation's start) stays as stored; a zero a flag chose is a state
            # of the game's data and stays (layout.md "Scale is the size")
            value = overrides.get((SCALE,))
            if isinstance(value, (tuple, list)) and any(
                isinstance(component, (int, float)) and abs(component) < 1e-6 for component in value[:2]
            ):
                del overrides[(SCALE,)]
        visible = overrides.get((VISIBLE,))
        if visible is None:  # a layer the author hid in the editor (designer helpers) starts hidden
            visible = bool(phoenixfields.get(element.node, "Visible", True))
            is_hidden = phoenixfields.get(element.node, "IsHidden") and measured.value(
                "layout.editor_hidden_starts_hidden"
            )
            visible = visible and (self.m_ctx.m_should_draw_editor_hidden or not is_hidden)
        visible = bool(visible)
        inputs = inputs_of(overrides, element.node)
        counts = overrides.get((CONSIDER_SIZE,))
        counts = bool(phoenixfields.get(element.node, "ConsiderSize", True) if counts is None else counts)
        if not visible and not is_sized and not (is_room_needed and counts):
            return self._hidden(element, overrides, inputs, parent_size)
        origin = (0.0, 0.0)
        if element.kind == "label" and not is_size(overrides.get((SIZE,))):  # its box may start at its text
            _, style, size_px = labels.label(self.m_ctx, element.node, overrides, self)
            origin = style.origin
        else:
            size_px = self.natural_size(element, overrides, inputs, f"{scope.m_key}:{element.guid}")
            placed = (
                self.m_ctx.root(element.template)
                if element.kind == "container" and not is_size(overrides.get((SIZE,)))
                else None
            )
            if placed is not None:  # its box starts where what it holds starts, above or left of it
                origin = self.start_of(element.template or "", placed, inputs, f"{scope.m_key}:{element.guid}")
        if element.kind == "group" and (SIZE,) not in overrides:  # a group is as large as what it holds
            size_px, origin = self.group_extent(element, scope, parent_size)  # from its smallest corner
        start = origin if element.kind in ("container", "group") else (0.0, 0.0)
        stretch = self.stretch_to(element, overrides, inputs)
        if stretch is not None:
            size_px = stretch[1]
        components = arrange.components(element.node)
        if SIZE_OVERRIDE in components and is_size(overrides.get((components[SIZE_OVERRIDE], OVERRIDE_SIZE))):
            size_px = tuple(float(value) for value in overrides[(components[SIZE_OVERRIDE], OVERRIDE_SIZE)][:2])
            origin = start = (0.0, 0.0)
        fraction = overrides.get((components[PPP], PPP_VALUE)) if PPP in components else None
        if fraction is None and PPP in components:  # not stored: the component's default (the main menu's list: 0, 0)
            fraction = component_default(self.m_ctx, element.node, (components[PPP], PPP_VALUE)) or (0.0, 0.0)
        ancestors = tuple(axis * self.m_ctx.window_factor() for axis in own_scale(matrix))  # as the game's, in pixels
        local = self.local(element, overrides, size_px, parent_size, fraction, ancestors, stretch and stretch[0], start)
        pad, align = arrange.read_child(components, overrides)
        rectangle = bounds(mul(local, translate(*origin)), *size_px)
        slot = arrange.SSlot(element.guid, local, size_px, rectangle, visible and counts, pad, align, does_hold=counts)
        return SChild(element, overrides, visible, counts, inputs, slot, origin)

    def _hidden(self, element: elements.SElement, overrides: dict, inputs: dict, parent_size) -> SChild:
        """A hidden child where no box of it is shown: at its place, no size (measuring a container's widget file
        would place that whole file for nothing)."""
        local = self.local(element, overrides, (0.0, 0.0), parent_size)
        return SChild(
            element,
            overrides,
            False,
            False,
            inputs,
            arrange.SSlot(element.guid, local, (0.0, 0.0), bounds(local, 0, 0), False),
        )

    def _children(self, parent, scope, matrix, parent_size, owner, measure_only, paint: SPaint,
                  rule: arrange.SRule | None = None) -> tuple | None:  # fmt: skip
        """Place a group's or a file's children; the box a layout component gives the group (None: none does)."""
        sized = owner is None and not measure_only  # the open file's boxes, the selection's outline among them
        is_room_needed = measure_only or rule is not None
        in_file = [
            self._child(element, scope, matrix, parent_size, sized, is_room_needed) for element in parent.children
        ]
        tips = info_tips(self.m_ctx, in_file)
        # the game's child array is the file's order, not the ZIndex's (layout.md "Layout components")
        box = None
        if rule is not None:
            slots = [k.slot for k in in_file]
            arrange.mark_background(rule, slots, [k.element.kind for k in in_file])
            box = arrange.arrange(rule, slots)
        for tip, reference in tips:
            arrange.hang(tip.slot, reference.slot)
            tip.origin = (0.0, 0.0)
        kids = draw_order(in_file, lambda k: is_mask_widget(k.element.node), lambda k: bool(phoenixfields.get(k.element.node, phoenixedit.RECEIVES_MASK)),
                          zindex_of)  # fmt: skip
        masks: list[SClip | None] = []  # None: the nearest intersecting mask is not drawn
        has_previous_mask = False
        for kid in kids:
            now_mask = is_mask_widget(kid.element.node)
            if now_mask and not has_previous_mask:
                masks.clear()  # a new run of masks starts its chain at the container's own mask
            has_previous_mask = now_mask
            self._visit(kid, scope, matrix, owner, measure_only, paint, masks)
        return box

    def _visit(self, kid: SChild, scope, matrix, owner, measure_only, paint: SPaint, masks: list) -> None:
        """Draw one child, and what it holds: a group's children, the widget file a container places."""
        element, size_px, world = kid.element, kid.slot.size, mul(matrix, kid.slot.local)
        if not measure_only:  # ``PositionConverter`` runs while its widget is visible, a ``Positioning`` source always
            positions.collect(self, scope, element.guid, element.node,
                              positions.SPlace(world, matrix, kid.overrides, kid.is_visible))  # fmt: skip
        overrides = follow_scale(getattr(scope, "m_graph", None), element, kid.overrides, own_scale(kid.slot.local))
        item_owner = owner if owner is not None else id(element.node)
        if owner is None:
            box_matrix = mul(world, translate(*kid.origin)) if any(kid.origin) else world
            self.m_frame.boxes[id(element.node)] = SBox(
                box_matrix, size_px, kid.is_visible, kid.is_counted, matrix, is_mask_widget(element.node)
            )
        is_design = self.m_ctx.m_is_design_view and self.m_ctx.m_play is None and not measure_only
        if is_design and element.guid in scope.unknown_targets():  # an enum nobody knows decides about it
            self._outline(mul(world, translate(*kid.origin)), size_px, item_owner, element.name)
        is_mask = is_mask_widget(element.node)
        if is_mask and is_intersecting(element.node):  # the nearest one decides whether anything shows
            masks[:] = [mask for mask in masks if mask is not None]
            if is_undrawn(self.m_ctx, scope, kid):
                masks.append(None)
        # "receives the mask" (clipping-and-masks.md)
        receives = bool(phoenixfields.get(element.node, phoenixedit.RECEIVES_MASK))
        if not kid.is_visible or (receives and not is_mask and None in masks):
            if not is_mask and not receives:
                masks.clear()
            return
        tint = drawn_tint(self.m_ctx, element.node, overrides)
        tinted_color = tuple(own * under // 255 for own, under in zip(paint.color, tint, strict=True))
        own_alpha = drawn_alpha(self.m_ctx, scope, element, overrides)
        clips = [*paint.clips, *(mask for mask in masks if mask is not None)] if receives else list(paint.clips)
        if not is_mask and not receives:
            masks.clear()  # a sibling that does not take the masks ends their run
        effect_values = read_effects(self.m_ctx, element.node, overrides) if element.kind in EFFECTED else {}
        below = replace(paint, color=tinted_color, alpha=paint.alpha * own_alpha, clips=tuple(clips),
                        effects={**paint.effects, **effects.drawn(effect_values)} if element.kind != "image" else paint.effects)  # fmt: skip
        cuts = False
        if not measure_only:
            self._emit(
                element,
                world,
                size_px,
                below,
                item_owner,
                overrides,
                is_mask,
                effect_values if element.kind == "image" else {},
            )
            if not is_mask:  # a mask takes no input (input.md "Masks and the hit test")
                cuts = playstate.record(self, kid, scope, world, below.clips, paint)  # where Play mode's input finds it
            below = replace(below, reach=(*paint.reach, (world, size_px)), is_cut=paint.is_cut or cuts)
            if element.kind == "image":  # a nine-slice off under a scaled ancestor
                unslice(self.m_ctx, self.m_frame.items[-1], element.node, overrides, own_scale(matrix))
                key = (*(self.m_trail or ()), scope.m_key, element.guid, scope.m_slot.index if scope.m_slot else None)
                picturesizing.resize(self.m_ctx, key, self.m_frame.items[-1], element.node, overrides,
                                     own_scale(kid.slot.local), own_scale(world))  # fmt: skip
        if is_mask and element.kind in MASK_KINDS:  # only a picture or a vector shape clips (layout.md "Draw order")
            soft = effect_values.get("soft_mask")
            soft = soft if soft is not None and soft.get("Enabled", True) else None
            dynamic_image = overrides.get((IMAGE_ID,), phoenixfields.get(element.node, "DynamicImageId")) or None
            image = dynamic_image if isinstance(dynamic_image, str) else None
            ref = picture_ref(self.m_ctx, phoenixfields.get(element.node, "Image"), image)
            clip = SClip(world, size_px, ref, soft, mask_mode_of(element.node))
            masks[:] = joined([*masks, replace(clip, uv=uv_part(self.m_ctx, element.node, overrides))])
        if element.kind == "container":
            self._place_file(kid, scope, world, owner, measure_only, below, item_owner)
        elif element.kind == "group":
            outer, self.m_parent_scale = self.m_parent_scale, own_scale(kid.slot.local)
            rule = self.group_rule(element, scope)
            box = self._children(element, scope, world, size_px, owner, measure_only, below, rule)
            self.m_parent_scale = outer
            if owner is None:  # a group's own box: a component's, else its children's bounds
                self._group_box(element, world, kid.is_counted, matrix, box)

    def _place_file(self, kid: SChild, scope, world, owner, measure_only, paint: SPaint, item_owner) -> None:
        """The widget file a container places, placed at the container with the values it passes in."""
        element = kid.element
        if not element.template or len(self.m_stack) >= MAX_DEPTH:
            return
        if element.template in self.m_stack:
            self.m_frame.notes.append(
                tr("ui.places_inside_itself_not_followed", name=element.name, template=element.template)
            )
            return
        root = self.m_ctx.root(element.template)
        if root is None:
            self.m_frame.notes.append(tr("ui.widget_file_not_game", name=element.name, template=element.template))
        elif not measure_only:
            index = scope.m_slot.index if scope.m_slot is not None else None
            size_px = kid.slot.size
            run = STemplateRun(stack=self.m_stack, owner=item_owner, paint=paint, data_owner=f"{scope.m_key}:{element.guid}",
                              scale=own_scale(kid.slot.local), trail=(*(self.m_trail or ()), (element.guid, index)),
                              box=(kid.origin, size_px), name=element.name,
                              placing=self._placing_key(element, scope), groups=tuple(listlayout.radial_groups(
                                  element.node, kid.overrides, lambda path: component_default(self.m_ctx, element.node, path))))  # fmt: skip
            cache_key = ("draw", id(root), element.template, inputs_key(self.m_ctx.m_samples, kid.inputs), world, item_owner, run.data_owner,
                  paint_key(paint), tuple(self.m_stack), run.trail, run.groups, run.box, run.name,
                  len(self.m_ctx.m_first_pictures))  # fmt: skip

            def make():
                sub_frame = SFrame(self.m_frame.size)
                sub_placer = CPlacer(self.m_ctx, sub_frame)
                sub_placer._template(element.template, root, world, kid.inputs, run)
                drawn = sub_frame.items, sub_frame.notes, sub_frame.hits, sub_frame.spans, sub_frame.ghosts
                return (*drawn, sub_placer.m_found, sub_frame.picks)

            items, notes, hits, spans, ghosts, found, picks = self._kept(cache_key, root, make)  # the same placing
            self.m_frame.picks.extend(picks)
            self.m_found.update(found)
            self.m_frame.ghosts.extend(outline for outline in ghosts if outline not in self.m_frame.ghosts)
            playstate.span(self.m_frame, (run.trail, element.template, world, kid.inputs, run), items, hits, spans)
            self.m_frame.items.extend(items)
            self.m_frame.notes.extend(notes)
            self.m_frame.hits.extend(hits)

    def _group_box(self, element: elements.SElement, world: Matrix, is_counted: bool, parent: Matrix,
                   fixed: tuple | None = None) -> None:  # fmt: skip
        """A group's own box: the one a layout component set (``fixed``), else its counting children's union
        (``is_counted`` and ``parent``: its own box's, kept)."""
        if fixed is not None:
            size_px = (max(fixed[2] - fixed[0], 1.0), max(fixed[3] - fixed[1], 1.0))
            at = mul(world, translate(fixed[0], fixed[1]))
            box = SBox(at, size_px, True, is_counted, parent)
            self.m_frame.boxes[id(element.node)] = box  # pattern: ok (the frame keys its boxes by node)
            return
        # what counts, as for its size (``group_size``)
        kids = [self.m_frame.boxes.get(id(k.node)) for k in element.children]
        rects = [bounds(box.matrix, *box.size) for box in kids if box is not None and box.is_counted]
        if rects:  # the union from its smallest corner, as a container's (layout.md "ConsiderSize and the size ...")
            inverse_world = invert(world)
            corners = [
                apply(inverse_world, x, y) for rect in rects for x, y in ((rect[0], rect[1]), (rect[2], rect[3]))
            ]
            near_x, near_y = _box_start([(*corner, *corner) for corner in corners])
            far_x, far_y = max(corner[0] for corner in corners), max(corner[1] for corner in corners)
            self.m_frame.boxes[id(element.node)] = SBox(
                mul(world, translate(near_x, near_y)), (max(far_x - near_x, 1.0), max(far_y - near_y, 1.0)), True,
                is_counted, parent,
            )  # fmt: skip

    def _emit(self, element, world, size_px, paint: SPaint, owner, overrides, is_mask, effect_values=None) -> None:
        node = element.node
        color, alpha, clips = paint.color, paint.alpha, list(paint.clips)
        blend = blend_of(phoenixfields.get(node, "BlendingMode"))
        if element.kind == "image":
            image = phoenixfields.get(node, "Image")
            dynamic_image = overrides.get((IMAGE_ID,), phoenixfields.get(node, "DynamicImageId")) or None
            dynamic_image = dynamic_image if isinstance(dynamic_image, str) else None
            # what a container passes down, then the picture's own
            effect_values = effects.drawn({**paint.effects, **(effect_values or {})})
            self.m_frame.items.append(SDrawItem("image", world, size_px, color, alpha, blend, picture_ref(self.m_ctx, image, dynamic_image),
                                             nine_slice(self.m_ctx, image), uv_part(self.m_ctx, node, overrides), clips=clips,
                                             owner=owner,
                                             is_mask=is_mask, effects=effect_values))  # fmt: skip
        elif element.kind == "label":
            text, style, _ = labels.label(self.m_ctx, node, overrides, self)
            labels.shade(style, color)
            self.m_frame.items.append(SDrawItem("text", world, size_px, color, alpha, blend, text=text, style=style,
                                             clips=clips, owner=owner))  # fmt: skip
            self.m_frame.items += labels.picture_items(
                self.m_ctx, node, text, style, size_px, world, self, paint, owner
            )
        elif element.kind == "video":
            self.m_frame.items.append(SDrawItem("video", world, size_px, color, alpha, blend, clips=clips, owner=owner))


def _box_start(boxes: list) -> tuple[float, float]:
    """Where the box round ``boxes`` (x0, y0, x1, y1) starts: the union from the first one, the origin not in it
    (read: layout.md "ConsiderSize and the size of a container")."""
    return min(box[0] for box in boxes), min(box[1] for box in boxes)


def place(key: str, root: dict, ctx: CContext, inputs: dict | None = None) -> SFrame:
    """The open file ``key`` (its decoded ``root``) placed: its draw items in drawing order and its elements' boxes."""
    if ctx.m_epoch != ctx.conditions():  # the view changed: nothing kept holds
        ctx.forget()
        ctx.m_epoch = ctx.conditions()
    size_px = tuple(phoenixfields.get(root, "ReferenceSize", (1920.0, 1080.0)))
    if elements.kind_of(root) != "template":
        return SFrame(size_px, notes=[tr("ui.only_widget_files_scenes_preview")])
    matrix = IDENTITY
    if ctx.m_window_aspect > 0:  # the game stretches the root per axis to the window, the height kept (layout.md)
        size_px, matrix = (
            (size_px[1] * ctx.m_window_aspect, size_px[1]),
            (size_px[1] * ctx.m_window_aspect / size_px[0], 0.0, 0.0, 1.0, 0.0, 0.0),
        )
    ctx.m_root_scale = own_scale(matrix)
    # FixedToParent: the window's height is no parent's own scale [M] (``measured.layout``)
    window = 1.0 if measured.value("layout.fixed_to_parent_ignores_window") else ctx.window_factor()
    run = STemplateRun(scale=(ctx.m_root_scale[0] * window, ctx.m_root_scale[1] * window))
    ctx.m_positions.opened(key)
    if ctx.m_play is None:
        ctx.m_first_pictures.clear()  # a picture is first drawn anew: no run-time replacement to size
    for attempt in range(REPLACE + positions.PASSES):
        ctx.m_memo.m_dropped = 0
        frame = SFrame(size_px)
        placer = CPlacer(ctx, frame)
        _, read = ctx.m_memo.gather(lambda current=placer: current._template(key, root, matrix, inputs or {}, run))
        dropped = ctx.m_memo.m_dropped  # a value a part of it read was made up or seeded after it was read
        moved = ctx.m_positions.keep(ctx.m_memo, positions.resolved(placer.m_found))  # for other places than before
        if not moved and (not dropped or attempt >= REPLACE - 1):
            break
    else:  # only outputs that still moved leave no break: say so rather than draw the last state silently
        frame.notes.append(tr("ui.preview_did_not_settle"))
    if not frame.items and bindings.reads_game_data(root):  # a scene the engine fills from lists and world data
        frame.notes.append(tr("ui.filled_at_run_time"))
    ctx.m_samples.m_seen = {}
    for token in read:  # what the frame read, kept results included: the sample panel lists it
        if isinstance(token, tuple) and token[0] == "sample" and not token[1].endswith("/"):
            ctx.m_samples.get(token[1])
    return frame
