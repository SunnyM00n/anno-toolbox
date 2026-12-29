"""What an asset's form and its tables decide, without a window: which values a form leaves out, what a table's cells
become as an XML block, an item added to or taken out of a list, how a flag set and a switch are read.

The asset form (``assetedit.assetform``) shows these results and passes the person's input in; every function takes
plain values (strings, elements, layers), so the checks need no widget. A cell is ``SCell``: its text and whether the
person may edit it (a nested block shows as XML and stays as the document has it).
"""

from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from ...infra.i18n import tr, trn
from . import visibility
from .schema import SSchema, SValueSpec
from .values import CLayers
from .xmltree import to_text

PLAIN = ""  # the one column of a list or an array whose items the schema gives no values: the item's own text
TRUE_TEXTS = ("1", "True", "true")
SEPARATE_KINDS = ("list", "array", "nested")  # the kinds whose value is a block, not a text


@dataclass(frozen=True)
class SCell:
    """One cell of a list's or an array's table."""

    text: str
    is_editable: bool = True


def is_on(text: str) -> bool:
    """A flag's stored text as a switch."""
    return text in TRUE_TEXTS


def switch_text(is_on_now: bool) -> str:
    return "1" if is_on_now else "0"


def flag_names(text: str) -> set[str]:
    """The names a flags value (``a;b``) holds."""
    return set(filter(None, text.split(";")))


def flags_text(names: list[str]) -> str:
    return ";".join(names)


def left_out_reason(
    path: tuple[str, ...],
    hidden: set[str],
    schema: SSchema,
    layers: CLayers,
    is_secondary_shown: bool,
    is_conditional_shown: bool,
) -> str:
    """Why a top-level value is not in the form: "secondary" (its template's) or "condition" (1800's visibility
    conditions fail), else empty."""
    if len(path) != 2:
        return ""
    if path[1] in hidden and not is_secondary_shown:
        return "secondary"
    if not is_conditional_shown and not visibility.is_shown(schema, layers, *path):
        return "condition"
    return ""


def left_out_text(left_out: dict[str, int]) -> str:
    """The form's note on the values it left out, by reason."""
    parts = []
    if left_out["secondary"]:
        parts.append(trn("assets.n_secondary_template_values", left_out["secondary"]))
    if left_out["condition"]:
        parts.append(trn("assets.values_whose_conditions_not_hold", left_out["condition"]))
    return tr("assets.not_shown_view_menu", parts=", ".join(parts))


def was_text(before: CLayers, now: CLayers, path: tuple[str, ...], kind: str) -> str | None:
    """What the game's own data has where this asset's value differs from it, else None (``before``: the game's
    layers, ``now``: the asset's)."""
    found_before, found_now = before.lookup(path), now.lookup(path)
    if kind in SEPARATE_KINDS:
        same = (to_text(found_before.element) if found_before.element is not None else "") == (
            to_text(found_now.element) if found_now.element is not None else ""
        )
        return None if same else tr("assets.game_differs")
    if found_before.text == found_now.text:
        return None
    return tr("assets.game_value", value=found_before.text or tr("common.none_in_brackets"))


def table_layout(
    spec: SValueSpec, element: ET.Element | None, names: list[str]
) -> tuple[list[str], list[ET.Element | None]]:
    """The row names and the row elements of a list (one row per ``Item``) or an array (one row per data set item)."""
    if spec.kind == "array":
        rows = names or [child.tag for child in (element if element is not None else [])]
        return rows, [element.find(row) if element is not None else None for row in rows]
    found = list(element.findall("Item")) if element is not None else []
    items: list[ET.Element | None] = [*found]
    return [str(k + 1) for k in range(len(items))], items


def cells_of(column_names: list[str], items: list[ET.Element | None]) -> list[list[SCell]]:
    """One row of cells per item, one cell per column; a nested block shows as XML and cannot be edited in a cell."""
    grid = []
    for item in items:
        row = []
        for column_name in column_names:
            cell = item if column_name == PLAIN else item.find(column_name) if item is not None else None
            if cell is None:
                row.append(SCell(""))
            elif len(cell) > 0:
                row.append(SCell(to_text(cell), False))
            else:
                row.append(SCell((cell.text or "").strip()))
        grid.append(row)
    return grid


def rebuilt_block(
    kind: str,
    path: tuple[str, ...],
    element: ET.Element | None,
    rows: list[str],
    column_names: list[str],
    cells: list[list[SCell | None]],
) -> ET.Element:
    """The block the table now says: a copy of ``element`` with the edited cells written into it. What a cell does
    not show (a nested block, a value the schema does not know) stays as the copy has it. ``cells``: the table's cells
    by row and column (None: no cell there)."""
    out = copy.deepcopy(element) if element is not None else ET.Element(path[-1])
    out.tag = path[-1]
    is_list = kind == "list"
    items = out.findall("Item") if is_list else []
    for row_index in range(len(cells)):
        node = (items[row_index] if row_index < len(items) else None) if is_list else out.find(rows[row_index])
        if node is None:
            node = ET.SubElement(out, "Item" if is_list else rows[row_index])
        for column_index, column_name in enumerate(column_names):
            cell = cells[row_index][column_index]
            if cell is not None and not cell.is_editable:
                continue  # kept from the copy
            write_cell(node, column_name, cell.text if cell is not None else "", should_drop_empty=is_list)
    return out


def write_cell(node: ET.Element, column_name: str, text: str, should_drop_empty: bool) -> None:
    """One cell's text into its row's element: the child ``col`` (made when there is text), or the element's own
    text for ``PLAIN``; ``should_drop_empty``: an emptied child is taken out (a list item lists only what it sets)."""
    if column_name == PLAIN:
        node.text = text
        return
    child = node.find(column_name)
    if child is None and text:
        child = ET.SubElement(node, column_name)
    if child is None:
        return
    if should_drop_empty and not text:
        node.remove(child)
    else:
        child.text = text


def with_item_added(schema: SSchema, path: tuple[str, ...], element: ET.Element | None) -> ET.Element:
    """The list block with one more ``Item``, filled with the defaults the schema gives a new item
    (``DefaultContainerValues``)."""
    out = copy.deepcopy(element) if element is not None else ET.Element(path[-1])
    item = ET.SubElement(out, "Item")
    defaults = schema.container_defaults.get(path[0])
    sample = defaults.find("/".join(path[1:])) if defaults is not None and len(path) > 1 else None
    for child in sample if sample is not None else []:
        item.append(copy.deepcopy(child))
    return out


def with_item_removed(element: ET.Element | None, row: int) -> ET.Element | None:
    """The list block without its ``row``-th item; None when there is no such row."""
    if element is None or not 0 <= row < len(element.findall("Item")):
        return None
    out = copy.deepcopy(element)
    out.remove(out.findall("Item")[row])
    return out
