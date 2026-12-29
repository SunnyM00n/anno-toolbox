"""The UI editor's Inspector (Qt): the selected element in sections - name and kind, layout, appearance, text, its
widget file's properties, components, effects, the bindings that name it - with every stored field in "All fields"
below, closed. A value is edited in place by an editor of its type; a value that is not the game's is marked and can
be put back.

``CPropertyPanel`` shows what the window gives it (``show_node``, then ``show_origins`` and ``show_bindings``) and
reports a wish as a signal; the window turns wishes into ``uidoc`` edits. The section table is ``inspectorsections``,
the editors are the core's ``suite.widgets.inspectorkit``. docs/apps/ui-editor.md, "The Inspector".
"""

from __future__ import annotations

import uuid

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHeaderView, QMenu, QTreeWidget, QTreeWidgetItem

from ..formats import phoenixedit, phoenixfields
from ..infra.i18n import N_, tr, trn
from ..suite.widgets import inspectorkit, widgets
from ..uiengine import bindings, clickrules, library
from ..uiengine import inspectdata as sections
from ..uiengine.components import hitarea
from ..uiengine.inspectdata import is_color, parse, parse_color, show
from .panels import ROLE, _item

TITLES = {sections.LAYOUT: N_("ui.section_layout"), sections.VISIBILITY: N_("ui.section_visibility"),
          sections.APPEARANCE: N_("ui.section_appearance"), sections.TEXT_SECTION: N_("ui.section_text")}  # fmt: skip
MARK_TIPS = {clickrules.FILE: N_("ui.mark_f_tip"), clickrules.RULE: N_("ui.mark_r_tip"),
             clickrules.OURS: N_("ui.mark_i_tip")}  # fmt: skip
REVERT_COLUMN = 3  # the narrow column that says "Revert" on a row whose value is not the game's


def mark(item: QTreeWidgetItem, which: str, tip: str = "") -> None:
    """Show a row's evidence mark in the third column, with what the mark means (and ``tip``) as its tool tip."""
    item.setText(2, f"[{which}]")
    item.setToolTip(2, "\n".join(part for part in (tr(MARK_TIPS[which]), tip) if part))


class CPropertyPanel(QTreeWidget):
    """The Inspector's rows. ``m_game_node``: the game's copy of the shown object (None: nothing to compare with)."""

    edit_field = Signal(object, str, object)  # node, field, value
    edit_color = Signal(object, str, tuple)  # node, field, rgb
    edit_value = Signal(object, object, int, object)  # instance, id path, type code, value
    edit_boxed_color = Signal(
        object, object, tuple
    )  # node, id path of an instance's property or None (its default), rgb
    remove_object = Signal(object, str, object)  # node, list field, object
    pick_reference = Signal(object, str, tuple)  # node, field, the kinds of file it takes
    rename = Signal(object, str)  # node, its new name
    said = Signal(str)  # why a typed value was not taken ("" once one was)

    def __init__(self) -> None:
        super().__init__()
        self.setColumnCount(4)
        self.setHeaderLabels([tr("ui.property"), tr("common.value"), tr("ui.type"), ""])
        self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.header().setSectionResizeMode(REVERT_COLUMN, QHeaderView.ResizeMode.ResizeToContents)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.itemChanged.connect(self._changed)
        self.itemClicked.connect(self._clicked)
        self.m_game_node: dict | None = None
        self.m_namer: library.CNamer | None = None  # of the object shown (the HitArea's property type)
        self.m_filter = ""
        self._m_is_filling = False
        self.m_delegate = inspectorkit.CValueDelegate(self)
        self.m_delegate.m_check = self.why_not
        self.m_delegate.rejected.connect(self._rejected)
        self.m_delegate.chooser_asked.connect(self._choose)
        self.setItemDelegate(self.m_delegate)

    # what is shown

    def show_node(self, node: dict | None, kind: str, namer: library.CNamer | None) -> None:
        self._m_is_filling = True
        self.m_namer = namer
        self.clear()
        if node is not None:
            self._identity(node, kind)
            self._sections(node)
            if namer is not None:
                if kind == "container":
                    self._template_values(node, namer)
                self._components(node, namer)
                if kind == "template":
                    self._own_properties(node)
            if kind == "template":
                self._constant_colors(node)
            self._effects(node)
            self._fields(node)
            self._builtins(kind)
        self._m_is_filling = False
        self.set_filter(self.m_filter)

    def set_filter(self, text: str) -> int:
        """Show only the rows that hold every word of ``text`` (kept for the next object shown); how many match."""
        self.m_filter = text
        return inspectorkit.filter_rows(self, text)

    def _identity(self, node: dict, kind: str) -> None:
        """Name and kind: the element's name (typed over to rename it), what it is, its GUID."""
        top = _item(self, [tr("ui.section_name_kind"), "", ""])
        top.setExpanded(True)
        name = phoenixedit.object_name(node)
        if name is not None and kind != "template":
            _item(top, [tr("common.name"), name, ""], ("name", node), is_editable=True)
        _item(top, [tr("ui.kind"), kind, node.get("schema_type", "")])
        guid = node.get("guid")
        if guid:  # as text, the way every reference to it is written
            shown = (
                str(uuid.UUID(bytes_le=bytes(guid)))
                if isinstance(guid, (bytes, bytearray)) and len(guid) == 16
                else str(guid)
            )
            _item(top, ["GUID", shown, ""])  # i18n: ok (the format's word)

    def _sections(self, node: dict) -> None:
        """Layout, Appearance, Text: the object's fields the section table names, in the table's order; a section
        none of whose fields the object has is left out."""
        placed: dict[str, list[phoenixfields.SField]] = {}
        for field_row in phoenixfields.fields_of(node):
            section = sections.section_of(field_row.name)
            if section is not None:
                placed.setdefault(section, []).append(field_row)
        for section in sections.SECTIONS:
            if section not in placed:
                continue
            top = _item(self, [tr(TITLES[section]), "", ""])
            top.setExpanded(True)
            mark(top, clickrules.OURS, tr("ui.section_choice_tip"))  # which field stands here is our choice
            for field_row in sorted(placed[section], key=lambda row: sections.place_of(row.name)):
                self._field_row(top, node, field_row)
            if section == sections.VISIBILITY:
                self._shape_row(top, node)

    def _fields(self, node: dict) -> None:
        """All fields: every field of the object's layout as the file stores it, closed until it is asked for."""
        top = _item(self, [tr("ui.fields"), "", node.get("schema_type", "")])
        for field_row in phoenixfields.fields_of(node):
            self._field_row(top, node, field_row)

    def _field_row(self, top, node: dict, field_row: phoenixfields.SField) -> None:
        name = phoenixfields.label(field_row)
        if (
            field_row.code == phoenixfields.EMBEDDED
            and field_row.objs
            and field_row.objs[0]["schema_type"] == "33d396c1"
        ):
            found = phoenixfields.color_of(node, field_row.schema["name"] or field_row.schema["hash"])
            palette, entry, rgb = found or (None, 0, (0, 0, 0))
            text = show(rgb) + (tr("ui.palette_entry", entry=entry) if palette else "")
            item = _item(top, [name, text, tr("common.colour_lower")], ("color", node, name), is_editable=True)
            item.setData(1, inspectorkit.EDITOR_ROLE, sections.COLOUR)
            inspectorkit.set_swatch(item, rgb)
            return
        if field_row.objs or field_row.code in (phoenixfields.OBJECTS, phoenixfields.OBJECT, phoenixfields.EMBEDDED):
            _item(
                top, [name, trn("ui.n_objects", len(field_row.objs)), field_row.kind], is_dim=not field_row.is_present
            )
            return
        names = phoenixfields.enum_names(name)
        value = field_row.value
        text = (
            sections.choice_text(value, names)
            if isinstance(value, int) and not isinstance(value, bool)
            else show(value)
        )
        item = _item(top, [name, text if field_row.is_present else "", field_row.kind], ("field", node, field_row),
                     field_row.editable, is_dim=not field_row.is_present)  # fmt: skip
        if field_row.editable:
            item.setData(1, inspectorkit.EDITOR_ROLE, sections.editor_of(field_row, names))
        if note := sections.note_of(field_row.name, value):
            item.setToolTip(1, tr(note))
        is_changed, theirs = sections.differs(field_row, self.m_game_node)
        if is_changed:
            shown = tr("ui.not_stored") if theirs is None else show(theirs)
            inspectorkit.mark_changed(item, tr("ui.changed_from_game", value=shown))
            if theirs is not None and field_row.editable:
                item.setText(REVERT_COLUMN, tr("ui.revert"))
                item.setData(REVERT_COLUMN, ROLE, theirs)
                item.setToolTip(REVERT_COLUMN, tr("ui.revert_tip", value=shown))

    def _shape_row(self, top, node: dict) -> None:
        """The shape of the widget's ``HitArea`` as a list (None among them: no pointer reaches it); a widget without
        the component says that its whole rectangle takes the pointer."""
        component = next((found for found in phoenixedit.objects(node, "Components")
                          if (phoenixfields.get(found, "ComponentTemplate") or "")[:8] == hitarea.GUID), None)  # fmt: skip
        if component is None:
            item = _item(top, [tr("ui.hit_area"), tr("ui.hit_area_absent"), ""], is_dim=True)
            item.setToolTip(1, tr("ui.hit_area_absent_tip"))
            return
        path = [int(phoenixfields.get(component, "UniqueId", 0) or 0), hitarea.SHAPE]
        given = {tuple(phoenixfields.get(value, "PropertyIdPath", []) or []): phoenixfields.get(value, "Value")
                 for value in phoenixedit.objects(node, "PropertyValues")}.get(tuple(path))  # fmt: skip
        declared = (
            self.m_namer.template(phoenixfields.get(component, "ComponentTemplate")) if self.m_namer is not None else {}
        )
        ptype = int(declared.get(hitarea.SHAPE, ("", -1))[1])
        code = given[0] if isinstance(given, tuple) else phoenixfields.TYPE_CODES.get(ptype)
        value = given[1] if isinstance(given, tuple) else hitarea.RECT  # unsaid: a rectangle (the engine's reading)
        item = _item(top, [tr("ui.hit_area"), clickrules.SHAPES.get(value, show(value)), "enum"],
                     ("shape", node, path, code), code is not None, is_dim=given is None)  # fmt: skip
        item.setData(
            1, inspectorkit.EDITOR_ROLE, inspectorkit.SEditor(inspectorkit.CHOICE, tuple(clickrules.SHAPES.values()))
        )
        theirs = (
            phoenixfields.property_values(self.m_game_node).get(tuple(path)) if self.m_game_node is not None else None
        )
        if self.m_game_node is not None and theirs != (given[1] if isinstance(given, tuple) else None):
            named = clickrules.SHAPES.get(theirs) if isinstance(theirs, int) else None
            shown = named or (tr("ui.not_stored") if theirs is None else show(theirs))
            inspectorkit.mark_changed(item, tr("ui.changed_from_game", value=shown))
            if theirs is not None and code is not None:
                item.setText(REVERT_COLUMN, tr("ui.revert"))
                item.setData(REVERT_COLUMN, ROLE, theirs)
                item.setToolTip(REVERT_COLUMN, tr("ui.revert_tip", value=shown))

    def show_lines(self, heading: str, lines: list[sections.SLine]) -> None:
        """Read-only lines under the section ``heading`` (made at the end where the object has none): what a line
        states carries its evidence mark, and its last column may offer an action."""
        if not lines:
            return
        self._m_is_filling = True
        tops = [self.topLevelItem(index) for index in range(self.topLevelItemCount())]
        top = next((found for found in tops if found is not None and found.text(0) == heading), None)
        if top is None:
            top = _item(self, [heading, "", ""])
            top.setExpanded(True)
        for line in lines:
            item = _item(top, [line.label, line.text, ""], ("line", line.run) if line.run is not None else None)
            item.setToolTip(1, line.tip or line.text)
            if line.mark:
                mark(item, line.mark)
            if line.action:
                item.setText(REVERT_COLUMN, line.action)
                item.setToolTip(REVERT_COLUMN, line.tip)
        self._m_is_filling = False
        inspectorkit.filter_rows(self, self.m_filter)

    def _template_values(self, node: dict, namer: library.CNamer) -> None:
        template = phoenixfields.get(node, "Template")
        properties = namer.template(template)
        if not properties:
            return
        given = {tuple(phoenixfields.get(property_value, "PropertyIdPath", []) or []): phoenixfields.get(property_value, "Value")
                 for property_value in phoenixedit.objects(node, "PropertyValues")}  # fmt: skip
        top = _item(self, [tr("ui.widget_files_properties"), "", template or ""])
        top.setExpanded(True)
        for uid, (name, ptype) in sorted(properties.items(), key=lambda entry: entry[1][0].lower()):
            self._value_row(top, node, name, ptype, [uid], given.get((uid,)))

    def _value_row(self, parent, node: dict, name: str, ptype: int, path: list[int], value) -> None:
        """One property an instance gives or leaves at its default; a colour is edited as a boxed colour."""
        code = phoenixfields.TYPE_CODES.get(ptype)
        text = show(value[1]) if isinstance(value, tuple) else tr("ui.its_default")
        kind = phoenixfields.ENUMS["PropertyType"].get(ptype, str(ptype))
        if is_color(ptype, value):
            item = _item(parent, [name, text, kind], ("boxed", node, path), is_editable=True, is_dim=value is None)
            item.setData(1, inspectorkit.EDITOR_ROLE, sections.COLOUR)
            inspectorkit.set_swatch(item, value[1].rgb if isinstance(value, tuple) else None)
            return
        _item(parent, [name, text, kind], ("value", node, path, code), code is not None, is_dim=value is None)

    def _components(self, node: dict, namer: library.CNamer) -> None:
        components = phoenixedit.objects(node, "Components")
        if not components:
            return
        given = {tuple(phoenixfields.get(property_value, "PropertyIdPath", []) or []): phoenixfields.get(property_value, "Value")
                 for property_value in phoenixedit.objects(node, "PropertyValues")}  # fmt: skip
        top = _item(self, [tr("ui.components"), "", str(len(components))])
        top.setExpanded(True)
        for component in components:
            template = phoenixfields.get(component, "ComponentTemplate") or ""
            uid = int(phoenixfields.get(component, "UniqueId", 0) or 0)
            item = namer.m_library.m_items.get(template)
            head = _item(top, [phoenixedit.object_name(component) or tr("ui.component_in_brackets"), item.name if item else template[:8], f"{uid:08x}"],
                         ("component", node, component))  # fmt: skip
            if item is not None:
                head.setToolTip(0, item.description)
            for prop_uid, (name, ptype) in namer.template(template).items():
                self._value_row(head, node, name, ptype, [uid, prop_uid], given.get((uid, prop_uid)))

    def _own_properties(self, root: dict) -> None:
        properties = bindings.custom_properties(root)
        top = _item(self, [tr("ui.custom_properties"), "", str(len(properties))])
        for custom_property in properties:
            details = bindings.property_info(custom_property)
            access = phoenixfields.ENUMS["PropertyAccessibility"].get(details["access"], str(details["access"]))
            default = show(details["default"][1]) if isinstance(details["default"], tuple) else ""
            is_colour = is_color(details["type"], details["default"])
            kind = f"{phoenixfields.ENUMS['PropertyType'].get(details['type'], details['type'])} {access}"
            item = _item(top, [details["name"], default, kind], ("boxed", custom_property, None) if is_colour else None,
                         is_editable=is_colour)  # fmt: skip
            if is_colour:
                item.setData(1, inspectorkit.EDITOR_ROLE, sections.COLOUR)
                inspectorkit.set_swatch(item, details["default"][1].rgb)

    def _constant_colors(self, root: dict) -> None:
        """The binding constants that hold a colour (the other constants are the bindings' own business)."""
        held = [
            (index, node)
            for index, node in enumerate(bindings.objects(root, bindings.CONSTANTS))
            if phoenixfields.boxed_color_object(node, "DefaultValue") is not None
        ]
        if not held:
            return
        top = _item(self, [tr("ui.constant_colours"), "", str(len(held))])
        top.setExpanded(True)
        for index, node in held:
            color = phoenixfields.get(node, "DefaultValue")[1]
            item = _item(
                top, [str(index), show(color), tr("common.colour_lower")], ("boxed", node, None), is_editable=True
            )
            item.setData(1, inspectorkit.EDITOR_ROLE, sections.COLOUR)
            inspectorkit.set_swatch(item, color.rgb)

    def _effects(self, node: dict) -> None:
        effects = phoenixedit.objects(node, "Effects")
        if effects:
            top = _item(self, [tr("common.effects"), "", str(len(effects))])
            for effect in effects:
                _item(top, [phoenixedit.object_name(effect) or tr("ui.effect_in_brackets"), phoenixfields.get(effect, "EffectTemplate") or ""],
                      ("effect", node, effect))  # fmt: skip

    def show_origins(self, rows: list[tuple[str, str, str]]) -> None:
        """Where the values the selected element is given came from (``gamedataview.origin_rows``), on top."""
        self._listed(0, tr("ui.where_values_come_from"), rows)

    def show_bindings(self, rows: list[tuple[str, str, str]]) -> None:
        """The bindings that name the selected element, as (operator, sources, targets), above "All fields"."""
        tops = [self.topLevelItem(index) for index in range(self.topLevelItemCount())]
        heads = [top.text(0) for top in tops if top is not None]
        place = heads.index(tr("ui.fields")) if tr("ui.fields") in heads else len(heads)
        self._listed(place, tr("ui.section_bindings"), rows)

    def _listed(self, place: int, title: str, rows: list[tuple[str, str, str]]) -> None:
        if not rows:
            return
        self._m_is_filling = True
        top = QTreeWidgetItem([title, "", str(len(rows))])
        self.insertTopLevelItem(place, top)
        for what, value, origin in rows:
            QTreeWidgetItem(top, [what, value, origin])
        top.setExpanded(True)
        self._m_is_filling = False
        inspectorkit.filter_rows(self, self.m_filter)

    def _builtins(self, kind: str) -> None:
        top = _item(self, [tr("ui.built_properties_binding_ends"), "", ""])
        for builtin in phoenixfields.builtins_of(kind):
            _item(
                top,
                [builtin.name, f"{builtin.uid:08x}", f"{builtin.owner} {builtin.kind} {builtin.vtype}"],
                is_dim=True,
            )

    # edits

    def value_of(self, item: QTreeWidgetItem, text: str) -> tuple[str, tuple] | None:
        """What typing ``text`` into a row asks for: (the signal's name, its arguments); None for a row that edits
        nothing. ``ValueError`` (or ``IndexError``) for a text the row's type does not read."""
        meta = item.data(1, ROLE)
        if not meta:
            return None
        if meta[0] == "field":
            _, node, field_row = meta
            names = phoenixfields.enum_names(phoenixfields.label(field_row))
            if names:  # an enum's row reads "value  Name": the name is no part of an edit
                text = text.split("  ")[0]
            return "edit_field", (
                node,
                field_row.schema["name"] or field_row.schema["hash"],
                parse(text, field_row.code, names),
            )
        if meta[0] == "color":
            return "edit_color", (meta[1], meta[2], parse_color(text))
        if meta[0] == "boxed":
            return "edit_boxed_color", (meta[1], meta[2], parse_color(text))
        if meta[0] == "value":
            _, node, path, code = meta
            return "edit_value", (node, path, code, parse(text, code))
        if meta[0] == "shape":
            _, node, path, code = meta
            by_name = {name: shape for shape, name in clickrules.SHAPES.items()}
            if text not in by_name:
                raise ValueError(tr("ui.hit_area_no_shape"))
            return "edit_value", (node, path, code, by_name[text])
        if meta[0] == "name":
            if not text.strip():
                raise ValueError(tr("ui.name_empty"))
            return "rename", (meta[1], text.strip())
        return None

    def why_not(self, item: QTreeWidgetItem, text: str) -> str:
        """Why a row cannot take ``text`` ("" when it can): what its editor asks before it writes."""
        try:
            self.value_of(item, text)
        except (ValueError, IndexError) as error:
            return tr("ui.value_not_taken", text=text, kind=item.text(2) or item.text(0), error=error)
        return ""

    def _changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._m_is_filling or column != 1:
            return
        try:
            found = self.value_of(item, item.text(1))
        except (ValueError, IndexError) as error:
            item.setForeground(1, QColor(220, 60, 60))
            self.said.emit(tr("ui.value_not_taken", text=item.text(1), kind=item.text(2) or item.text(0), error=error))
            return
        if found is not None:
            self.said.emit("")
            getattr(self, found[0]).emit(*found[1])

    def _rejected(self, item: QTreeWidgetItem, text: str, why: str) -> None:
        """The editor's text was refused: say why and open the editor again on what was typed."""
        self.said.emit(why)

        def again() -> None:
            self.editItem(item, 1)
            self.m_delegate.set_editor_text(text)

        QTimer.singleShot(0, again)

    def _clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """A click on a row's "Revert": the game's value is written back."""
        meta = item.data(1, ROLE)
        if column != REVERT_COLUMN or not item.text(REVERT_COLUMN) or not meta:
            return
        if meta[0] == "line":
            meta[1]()  # a line's own action (a flag turned over for the preview)
        elif meta[0] == "shape":
            self.edit_value.emit(meta[1], meta[2], meta[3], item.data(REVERT_COLUMN, ROLE))
        if column == REVERT_COLUMN and item.text(REVERT_COLUMN) and meta and meta[0] == "field":
            field_row = meta[2]
            self.edit_field.emit(
                meta[1], field_row.schema["name"] or field_row.schema["hash"], item.data(REVERT_COLUMN, ROLE)
            )

    def _choose(self, item: QTreeWidgetItem) -> None:
        """The button beside a row's line: the colour dialog, or the list of files a reference takes."""
        meta = item.data(1, ROLE)
        if not meta:
            return
        if meta[0] in ("color", "boxed"):
            self.choose_color(item)
        elif meta[0] == "field":
            name = meta[2].schema["name"] or meta[2].schema["hash"]
            kinds = sections.kind_of_field(name)
            if kinds:
                self.pick_reference.emit(meta[1], name, kinds)

    def choose_color(self, item: QTreeWidgetItem) -> None:
        """The colour dialog for a colour row, starting at the colour it shows; the chosen one is its new text."""
        try:
            start = QColor(*parse_color(item.text(1)))
        except ValueError:  # "its default": nothing to start from
            start = QColor(255, 255, 255)
        chosen = widgets.pick_qcolor(self, start)
        if chosen is not None:
            item.setText(1, show((chosen.red(), chosen.green(), chosen.blue())))

    def contextMenuEvent(self, event) -> None:
        item = self.itemAt(event.pos())
        if item is None:
            return
        meta = item.data(1, ROLE)
        menu = QMenu(self)
        if meta and meta[0] in ("color", "boxed"):
            menu.addAction(tr("assets.pick_colour"), lambda: self.choose_color(item))
        elif meta and meta[0] == "field":
            name = meta[2].schema["name"] or meta[2].schema["hash"]
            kinds = sections.kind_of_field(name) if meta[2].code in phoenixfields.REFS else None
            if kinds:
                menu.addAction(
                    tr("ui.choose_the_name", name=name), lambda: self.pick_reference.emit(meta[1], name, kinds)
                )
            if item.text(REVERT_COLUMN):
                menu.addAction(item.toolTip(REVERT_COLUMN), lambda: self._clicked(item, REVERT_COLUMN))
        elif meta and meta[0] in ("component", "effect"):
            field = "Components" if meta[0] == "component" else "Effects"
            label = tr("ui.remove_component") if meta[0] == "component" else tr("ui.remove_effect")
            menu.addAction(label, lambda: self.remove_object.emit(meta[1], field, meta[2]))
        if menu.actions():
            menu.exec(event.globalPos())
