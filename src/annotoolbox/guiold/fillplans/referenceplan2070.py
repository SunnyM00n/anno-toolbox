"""What the reference sheet gives a dialog: the state the running game held that no file and no known rule states.

``fills(reference, files, dialog)`` is the entry: ``SSheetFills`` with the values to write (each marked measured, never
proof), the disagreements where the sheet differs from a value a file or template states (reported, never written) and
the counts of what was applied and left out. ``fill_dialog`` writes them into a copy of the dialog. Only a value every
reading of the dialog held is used; a window that some readings lack or whose value varies is left as it is
(docs/ui/2070/reference-sheet.md).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from itertools import combinations

from ...sources.assetdb import decimal
from .. import eventscripts2070, measured
from ..files import COldGui
from ..gui2070 import SWidget, extent, is_on
from ..reference2070 import VARYING, CReference
from ..values import ESource, SFill, measured_fill
from ..valuesapply import apply_expanded, child_keys, expanded

VISIBILITY, PAGES, TOGGLES, SCALES, SIZES, ORDERS, SCROLLS = (
    "game_visibility_at_rest", "game_pages_at_rest", "game_toggles_at_rest", "game_scale_at_rest",
    "game_sizes_by_code", "game_order_at_rest", "game_scroll_at_rest",
)  # fmt: skip
# the kind each record's stand-ins are counted under, in the order of the reports
KINDS = {VISIBILITY: "shown", PAGES: "page", TOGGLES: "toggled", SCALES: "scale", SIZES: "size", ORDERS: "order",
         SCROLLS: "scroll"}  # fmt: skip
TOLERANCE = 1e-3  # two scales are one where they differ by less
# the sheet's key of each kind that a record can hold varying
VARYING_KEYS = {"s": "shown", "g": "toggled", "c": "scale", "h": "scroll", "x": "size"}


@dataclass
class SSheetFills:
    """The values to write, the lines for a value the sheet and a file or template state differently, and the counts:
    stand-ins ``applied`` per kind, values left out because the readings differ (``varying``) and windows left alone
    (``left_out``: ``partial`` held by some readings only, ``ambiguous`` a name the dialog holds twice, ``screen`` a
    size that depends on the screen)."""

    fills: list[SFill] = field(default_factory=list)
    disagreements: list[str] = field(default_factory=list)
    applied: Counter = field(default_factory=Counter)
    varying: Counter = field(default_factory=Counter)
    left_out: Counter = field(default_factory=Counter)


@dataclass(frozen=True)
class SSheetFilled:
    """A dialog with the sheet's values written (the dialog itself where none applies), and those naming no window."""

    dialog: SWidget
    sheet: SSheetFills
    missed: tuple[SFill, ...] = ()


class _CRun:
    """One dialog's walk: the sheet's record of each window against the dialog's own."""

    def __init__(
        self, reference: CReference, files: COldGui, dialog: SWidget, screen: str | None, is_page_kept: bool
    ) -> None:
        self.m_reference, self.m_id, self.m_is_page_kept = reference, dialog.path_id, is_page_kept
        self.m_files, self.m_templates = files, files.templates()
        self.m_paths = Counter(_paths(dialog, dialog.path_id))
        self.m_out = SSheetFills()
        self.m_main = reference.main_size(dialog.path_id)
        self.m_screen = screen
        self.m_readings = reference.readings_of(dialog.path_id, self.m_main)
        self.m_date = (reference.dates or [""])[-1]
        self.m_others = [size for size in reference.sizes_of(dialog.path_id) if size != self.m_main]

    def at_other_sizes(self, keys: tuple[str, ...]) -> list[dict]:
        """The sheet's records of the window at ``keys`` at every screen size but the main one (those that hold it)."""
        found = (_lookup(self.m_reference.tree(self.m_id, size), keys) for size in self.m_others)
        return [record for record in found if record is not None]

    def agreed(self, record: dict, keys: tuple[str, ...]) -> dict:
        """``record`` with a value the screen sizes disagree on made varying: a state, a page, a scroll or an order held
        at one size and held otherwise at another is the game's to settle, not a rest state."""
        others = self.at_other_sizes(keys)
        out = dict(record)
        for key in ("s", "g", "a", "h"):
            if key in record and any(key in other and other[key] != record[key] for other in others):
                out[key] = VARYING
        names = _kids_order(record)
        for other in others:
            common = [name for name in names if name in other.get("k", {})]
            if len(common) > 1 and common != [name for name in other["k"] if name in common]:
                out["o"] = VARYING
        return out

    def fill(
        self, kind: str, path: str, prop: str, value: object, ident: str, why: str, is_extra: bool = False
    ) -> None:
        """Writes one value; a stand-in counts once under ``kind``, whatever the number of properties it takes
        (``is_extra``: a further property of the stand-in just written)."""
        if measured.value(ident):
            note = f"measured in the game, {self.m_date} ({self.m_readings} readings): {why}"
            self.m_out.fills.append(measured_fill(path, prop, value, ESource.STORED, ident, note))
            self.m_out.applied[kind] += 0 if is_extra else 1

    def walk(self, widget: SWidget, record: dict, path: str, keys: tuple[str, ...]) -> None:
        """The sheet's children of ``widget`` against its own, in order (a repeated name is told apart by its number)."""
        kids, seen = record.get("k", {}), Counter()
        page = self._page(widget, record, path)
        if page is None and self.m_paths[path] == 1:
            self._order(widget, record, path)
        is_unread = widget.kind == "BOXLAYOUT" and not _readings_read(kids)  # its rows move with what shows
        for child in widget.children:
            seen[child.path_id] += 1
            if page is not None and child.path_id != page:
                continue  # the card fill keeps the page the game showed: the others hold nothing to fill
            name = f"{child.path_id}#{seen[child.path_id]}"
            found = kids.get(name)
            if found is None:
                continue
            found = self.agreed(found, (*keys, name))
            here = f"{path}/{child.path_id}"
            if self.m_paths[here] != 1:  # a name that is not the dialog's only one is no address
                self.m_out.left_out["ambiguous"] += 1
            elif "n" in found:
                self.m_out.left_out["partial"] += 1
            else:
                self.window(child, found, here, (*keys, name), is_unread)
            self.walk(child, found, here, (*keys, name))

    def window(
        self, widget: SWidget, record: dict, path: str, keys: tuple[str, ...], is_in_unread_box: bool = False
    ) -> None:
        """``is_in_unread_box``: the widget is a row of a box layout whose shown rows the readings give no rectangle
        for, so a state of it would move its siblings with nothing to hold the result against."""
        props = self.m_templates.effective(widget)
        for key, kind in VARYING_KEYS.items():
            if record.get(key) == VARYING and (key != "x" or record.get("m")):
                self.m_out.varying[kind] += 1
        self._visibility(props, record, path, is_in_unread_box)
        is_toggled = self._toggle(props, record, path)
        self._scale(widget, props, record, path, is_toggled)
        self._size(props, record, path, keys)
        self._scroll(props, record, path)

    def _visibility(self, props: dict, record: dict, path: str, is_in_unread_box: bool = False) -> None:
        state = record.get("s")
        is_stored = is_on(props, "VISIBLE", True) and not is_on(props, "HIDDEN")
        if state in (0, 1) and bool(state) != is_stored and is_in_unread_box:
            self.m_out.left_out["box"] += 1
        elif state in (0, 1) and bool(state) != is_stored:
            self.fill("shown", path, "VISIBLE", bool(state), VISIBILITY, "shown" if state else "hidden")

    def _page(self, widget: SWidget, record: dict, path: str) -> str | None:
        """The page of a card layout the game showed, written as the layout's card; None where it is not known."""
        page = record.get("a")
        if widget.kind != "CARDLAYOUT" or not isinstance(page, str):
            return None
        if page == VARYING:
            self.m_out.varying["page"] += 1
            return None
        name = page.rsplit("#", 1)[0]
        if sum(1 for child in widget.children if child.path_id == name) != 1:
            return None
        self.fill("page", path, "PAGE" if self.m_is_page_kept else "CARD", name, PAGES, "the page showing")
        return name

    def _order(self, widget: SWidget, record: dict, path: str) -> None:
        """The order the game kept the children in, where it is not the file's: the children both have, in the sheet's
        order (a child the sheet lacks, as a hidden one, or only the game holds, keeps its place). Not where the readings
        or the screen sizes ordered them differently, and a box layout's only where its readings' rectangles follow
        it (``_readings_follow``)."""
        kids = record.get("k", {})
        if len(widget.children) < 2 or widget.kind == "CARDLAYOUT":
            return
        if record.get("o") == VARYING:
            self.m_out.varying["order"] += 1
            return
        in_file = child_keys(widget.children)
        common = [key for key in in_file if key in kids and "n" not in kids[key]]
        in_game = [key for key in kids if key in common]
        if (
            in_game != common
            and widget.kind == "BOXLAYOUT"
            and not _readings_follow(kids, in_game, self.m_templates.effective(widget))
        ):
            self.m_out.left_out["order"] += 1  # a box stacks its rows by the order: the readings must show it
            return
        if (
            in_game != common
            and widget.kind != "BOXLAYOUT"
            and not self._moved_overlap(widget, in_file, common, in_game)
        ):
            self.m_out.left_out["order"] += (
                1  # the old engine's internal child order: no sibling it moved is drawn over
            )
            return
        if in_game != common:
            self.fill("order", path, "ORDER", in_game, ORDERS, f"{len(in_game)} children in the game's order")

    def _moved_overlap(self, widget: SWidget, in_file: list[str], common: list[str], in_game: list[str]) -> bool:
        """Whether two children whose place the game's order changes overlap: only then the order is seen (what is
        drawn over what, which one a click reaches), else it is the old engine's internal child order, which Phoenix
        has no use for. The rectangles are the file's, in the parent's client area."""
        moved = {
            key for before, after in zip(common, in_game, strict=True) if before != after for key in (before, after)
        }
        rects = {
            key: extent(self.m_templates.effective(child))
            for key, child in zip(in_file, widget.children, strict=True)
            if key in moved
        }
        return any(_overlap(a, b) for a, b in combinations(rects.values(), 2))

    def _toggle(self, props: dict, record: dict, path: str) -> bool:
        """Writes the toggled state the game held where it differs from the file's; returns the state the preview has."""
        held, stored = record.get("g"), is_on(props, "TOGGLED")
        if held not in (0, 1) or bool(held) == stored or (held and not is_on(props, "TOGGLEBUTTON")):
            return stored
        self.fill("toggled", path, "TOGGLED", str(held), TOGGLES, "toggled" if held else "not toggled")
        if held:
            self.fill("toggled", path, "STATE", "Checked", TOGGLES, "a toggled button draws its checked picture", True)
        return bool(held)

    def _scale(self, widget: SWidget, props: dict, record: dict, path: str, is_toggled: bool) -> None:
        """The scale the game held: written only where neither a file, a template nor a rule (the script's rest scale)
        gives one; reported where one of them gives another."""
        held = record.get("c", (1.0, 1.0))
        if held == VARYING:
            return
        rest = None if is_toggled else eventscripts2070.rest_scale(widget.events)
        stored = [decimal(props.get(name), 1.0) for name in ("SCALEX", "SCALEY")]
        if rest is None and ("SCALEX" in props or "SCALEY" in props):
            if any(abs(a - b) > TOLERANCE for a, b in zip(stored, held, strict=True)):
                self.m_out.disagreements.append(f"{path}: the file gives scale {stored}, the game held {list(held)}")
            return
        if rest is not None:  # a rule's result is never replaced by the sheet
            if any(abs(rest - value) > TOLERANCE for value in held):
                self.m_out.disagreements.append(
                    f"{path}: the script's rest scale is {rest}, the game held {list(held)}"
                )
            return
        shown = [rest, rest] if rest is not None else [1.0, 1.0]
        if any(abs(a - b) > TOLERANCE for a, b in zip(shown, held, strict=True)):
            why = f"rests at scale {list(held)}"
            self.fill("scale", path, "SCALEX", held[0], SCALES, why)
            self.fill("scale", path, "SCALEY", held[1], SCALES, why, True)
            self.fill(
                "scale", path, "SCALEFIXED", "1", SCALES, "no script's scale replaces it", True
            )  # (``scene._node``)

    def _held_extent(self, record: dict, keys: tuple[str, ...]) -> list | None:
        """The rectangle the game gave a window it places itself. A caller that places at a screen (``screen``) takes the
        sheet's reading at that screen; at another size the rectangle counts only where every size agrees on it."""
        if not record.get("m") or not isinstance(record.get("x"), list):
            return None
        if self.m_screen is None:
            return record["x"]
        if self.m_reference.readings_of(self.m_id, self.m_screen):
            at_screen = _lookup(self.m_reference.tree(self.m_id, self.m_screen), keys)
            return at_screen["x"] if at_screen and isinstance(at_screen.get("x"), list) else None
        # no reading at the screen: a size counts only where at least two sizes hold the window and agree on it (a size
        # that differs between sizes or readings, as a vote's share or a count, is the game's state, not a stand-in)
        others = self.at_other_sizes(keys)
        if others and all(other.get("x") == record["x"] for other in others):
            return record["x"]
        self.m_out.left_out["screen"] += 1
        return None

    def _size(self, props: dict, record: dict, path: str, keys: tuple[str, ...]) -> None:
        """The size of a window the game places itself: the file's stored size is only its designer's."""
        held = self._held_extent(record, keys)
        if held is None:
            return
        left, top, right, bottom = held
        stored = extent(props)
        for index, (prop, value) in enumerate((("WIDTH", right - left), ("HEIGHT", bottom - top))):
            if value != stored[2 + index]:
                self.fill("size", path, prop, value, SIZES, f"a window the game sizes itself: {value}")

    def _scroll(self, props: dict, record: dict, path: str) -> None:
        """Where the game left a scroll box scrolled (across, down), where the file stores none."""
        held = record.get("h")
        if not isinstance(held, list):
            return
        is_counted = False
        for prop, value in zip(("SCROLLX", "SCROLLY"), held, strict=True):
            if prop not in props and value != 0.0:
                self.fill("scroll", path, prop, value, SCROLLS, f"scrolled to {value}", is_extra=is_counted)
                is_counted = True


def _kids_order(record: dict) -> list[str]:
    return list(record.get("k", {}))


def _overlap(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> bool:
    """Whether two (left, top, width, height) rectangles share an area; touching edges share none."""
    return (
        first[0] < second[0] + second[2]
        and second[0] < first[0] + first[2]
        and first[1] < second[1] + second[3]
        and second[1] < first[1] + first[3]
    )


def _readings_read(kids: dict) -> bool:
    """Whether the readings give a rectangle for every shown child of a window (``d`` of its records)."""
    return all(
        isinstance(record.get("d"), list)
        for record in kids.values()
        if isinstance(record, dict) and record.get("s") == 1
    )


def _readings_follow(kids: dict, order: list[str], props: dict) -> bool:
    """Whether the readings' drawn rectangles of the shown children, in ``order``, follow the box's own stacking
    (``placing._stack``): a box puts its rows by the order, so only rectangles that step in its direction show that the
    game's order is the layout's. The direction is the box's: rows or columns (``LINE_ORDER``), ``LINECOLUMNCOUNT`` to a
    line, mirrored by ``LEFT_TO_RIGHT`` / ``TOP_TO_BOTTOM`` 0. A child with no rectangle (the readings differ, none was
    kept) cannot show it, nor can fewer than two drawn rows; a row that reads all zero is not drawn, but it still holds its
    place in the line, so lines are counted over the shown rows and only the steps between drawn rows are compared."""
    spots: list[tuple[int, list]] = []  # (position among the shown rows, the drawn rectangle's origin)
    shown = 0
    for key in order:
        if kids[key].get("s") != 1:
            continue
        rect = kids[key].get("d")
        if not isinstance(rect, list) or len(rect) < 2:
            return False
        if any(rect):
            spots.append((shown, rect[:2]))
        shown += 1
    if len(spots) < 2:  # our placing stacks the hidden rows too, so one drawn row shows nothing of the order
        return False
    along = 0 if str(props.get("LINE_ORDER", "1")).strip() == "0" else 1
    mirrored = (not is_on(props, "LEFT_TO_RIGHT", True), not is_on(props, "TOP_TO_BOTTOM", True))
    per = max(1, int(decimal(props.get("LINECOLUMNCOUNT"), 1)))
    is_wrapping = str(props.get("BOXLAYOUT_BEHAVIOUR", "0")).strip() == "1"

    def follows(axis: int, step: float) -> bool:
        return step < 0 if mirrored[axis] else step > 0

    for (first, before), (last, after) in zip(spots, spots[1:], strict=False):
        on_line = follows(along, after[along] - before[along])
        on_next = follows(1 - along, after[1 - along] - before[1 - along])
        if is_wrapping:  # where a line ends depends on the sizes: either step shows the order
            if not (on_line or on_next):
                return False
        elif not (on_next if any(index % per == 0 for index in range(first + 1, last + 1)) else on_line):
            return False
    return True


def _paths(widget: SWidget, path: str) -> list[str]:
    out = [path]
    for child in widget.children:
        out += _paths(child, f"{path}/{child.path_id}")
    return out


def _lookup(roots: dict, keys: tuple[str, ...]) -> dict | None:
    """The record of the window at ``keys`` (the root's key first) in a sheet tree; None where it has none."""
    record = next((rec for name, rec in roots.items() if name.upper() == keys[0].upper()), None)
    for key in keys[1:]:
        if record is None:
            return None
        record = record.get("k", {}).get(key)
    return record


def _is_gated(fill, gated: tuple[str, ...]) -> bool:
    """A visibility fill of a window at or below a gated name."""
    return fill.prop == "VISIBLE" and any(name in fill.window.split("/")[1:] for name in gated)


def fills(
    reference: CReference, files: COldGui, dialog: SWidget, screen: str | None = None, is_page_kept: bool = False
) -> SSheetFills:
    """The sheet's values for ``dialog`` (its instances expanded: ``valuesapply.expanded``), none where the sheet does
    not hold it. ``screen``: the screen size the caller places at (``"1920x1080"``): the sizes the game gave windows come
    from its reading there (``CReference.sizes_of``), not the main size's. ``is_page_kept``: a card layout's page is
    written as ``PAGE`` (the others stay placed), not ``CARD`` (the others go)."""
    roots = reference.tree(dialog.path_id, reference.main_size(dialog.path_id))
    root_key = f"{dialog.path_id.upper()}#1"
    record = next((rec for name, rec in roots.items() if name.upper() == root_key), None)
    run = _CRun(reference, files, dialog, screen, is_page_kept)
    if record is not None:
        key = next(name for name in roots if name.upper() == root_key)
        run.walk(dialog, run.agreed(record, (key,)), dialog.path_id, (key,))
    return run.m_out


def fill_dialog(
    reference: CReference,
    files: COldGui,
    dialog: SWidget,
    screen: str | None = None,
    is_page_kept: bool = False,
    *,
    gated: tuple[str, ...] = (),
) -> SSheetFilled:
    """``dialog`` with the sheet's values written (``fills`` says the arguments); the dialog itself where none applies
    (its instances stay unexpanded). ``sheet`` of the result holds the counts the caller reports. ``gated``: names of
    windows the caller shows by a gate of its own: neither they nor anything below them is shown or hidden by the sheet
    (counted under ``left_out["rule"]``)."""
    tree = expanded(files, dialog)
    sheet = fills(reference, files, tree, screen, is_page_kept)
    if gated:
        kept = [fill for fill in sheet.fills if not _is_gated(fill, gated)]
        dropped = len(sheet.fills) - len(kept)
        if dropped:
            sheet.fills = kept
            sheet.applied["shown"] -= dropped
            sheet.left_out["rule"] += dropped
    if not sheet.fills:
        return SSheetFilled(dialog, sheet)
    filled, missed = apply_expanded(files, tree, sheet.fills)
    filled.design = dialog  # a reader that places the design (every window a builder turns into a piece) reads this
    return SSheetFilled(filled, sheet, tuple(missed))
