"""The checks of a written dialog on the source level (L0 of docs/ui/old-gui-writer.md, section 5.2): a written file read
back by ``guiold`` gives the edited tree, and a source read and written with no edit gives the same bytes.

``verify(composed, edit, old)`` returns what differs, ``round_trip(old)`` the files of the game that do not survive a
write without an edit. Both give an empty list when all is well.
"""

from __future__ import annotations

import copy
import xml.etree.ElementTree as ET

from .files import COldGui
from .gui2070 import CGuiFileError, SEvent, SWidget, parse_widget_file, parse_xml
from .guiedit2070 import SGuiEdit, SWidgetSpec
from .guiwrite2070 import SComposed
from .xmlspans import CXmlText, SSpan


def _expected_prop(value: object) -> str | dict:
    if isinstance(value, dict) and value:
        return {name: _expected_prop(inner) for name, inner in value.items()}
    return value.strip() if isinstance(value, str) else ""


def expected_widget(spec: SWidgetSpec) -> SWidget:
    """The tree ``parse_widget_file`` gives for a widget written from ``spec``."""
    return SWidget(
        spec.kind,
        spec.path_id,
        spec.uid,
        list(spec.templates),
        {name: _expected_prop(value) for name, value in spec.props.items()},
        [expected_widget(child) for child in spec.children],
        [SEvent(event.type, event.slot, event.script.replace("\r\n", "\n")) for event in spec.events],
    )


def _set_props(props: dict, new: dict) -> None:
    for name, value in new.items():
        if isinstance(value, dict) and value and isinstance(props.get(name), dict):
            _set_props(props[name], value)
        else:
            props[name] = _expected_prop(value)


def expected_file(original: SWidget, edit: SGuiEdit, file: str) -> SWidget:
    """The tree of a shipped file once the edit is applied, worked out on the parsed tree, not on the text."""
    root = copy.deepcopy(original)
    by_uid = {widget.uid: widget for widget in root.walk() if widget.uid is not None}
    for change in (c for c in edit.changes if c.file == file):
        _set_props(by_uid[change.uid].props, change.props)
    for hiding in (h for h in edit.hidden if h.file == file):
        _set_props(by_uid[hiding.uid].props, {"VISIBLE": "0"})
    for addition in (a for a in edit.additions if a.file == file):
        parent = by_uid[addition.parent]
        place = len(parent.children)
        if addition.after is not None:
            place = 1 + next(i for i, child in enumerate(parent.children) if child.uid == addition.after)
        parent.children.insert(place, expected_widget(addition.widget))
    return root


def verify(composed: SComposed, edit: SGuiEdit, old: COldGui) -> list[str]:
    """Each written file read back and held against the edit's tree; the reasons it differs (none: all agree)."""
    new_files = {item.file: item.widget for item in edit.new_files}
    problems = []
    for file in [*composed.created, *composed.changed]:
        if file.endswith("poolgroups.xml"):
            continue
        try:
            read_back = parse_widget_file(composed.files[file])
        except CGuiFileError as error:
            problems.append(f"{file}: written, but it cannot be read back: {error}")
            continue
        expected = (
            expected_widget(new_files[file])
            if file in new_files
            else expected_file(
                old.dialog(file) if file.endswith(".dlg") else parse_widget_file(old.read(file)), edit, file
            )
        )
        if read_back != expected:
            problems.append(f"{file}: reading it back does not give the edited tree")
    return problems


def _shape(span: SSpan, element: ET.Element) -> bool:
    return (
        span.tag == element.tag
        and len(span.children) == len(element)
        and all(_shape(child, node) for child, node in zip(span.children, element, strict=True))
    )


def round_trip(old: COldGui) -> list[str]:
    """The dialogs and templates of the game that a write with no edit does not give back byte for byte, or whose
    elements the scanner does not find as the XML reader does."""
    problems = []
    for path, entry in sorted(old.m_entries.items()):
        if entry.kind not in ("dialog", "template"):
            continue
        data = old.read(path)
        try:
            document = CXmlText(data)
            if document.result() != data:
                problems.append(f"{path}: written without an edit it differs")
            elif not _shape(document.m_root, parse_xml(data)):
                problems.append(f"{path}: the scanner and the XML reader find different elements")
        except CGuiFileError as error:
            problems.append(f"{path}: {error}")
    return problems
