"""Anno 2070's dialogs written from a dialog edit: the game's own source text with only the touched parts changed, and
the new dialogs and templates in the game's own style (docs/ui/old-gui-writer.md, section 2.2).

``compose(edit, old)`` checks the edit (``guicheck2070``) and gives the bytes of every file to write, ``poolgroups.xml``
among them when a dialog is new. It raises ``CGuiRefused`` with the reasons when a rule is broken. Reading the result
back is ``guiverify2070``; putting it into a folder is ``guifolder2070``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .files import COldGui
from .gui2070 import CGuiFileError
from .guicheck2070 import CGuiIndex, SProblem, check_edit
from .guiedit2070 import SAddition, SGuiEdit, SWidgetSpec
from .poolgroups2070 import POOLGROUPS, add_frames
from .xmlspans import CXmlText, SSpan, cdata, escape, render_element

UNIT = "  "
EOL = "\r\n"  # every file of the game has it
AFTER_PROPERTIES = ("EVENTLIST", "MODEL")  # a new property goes in before these and before the widgets


class CGuiRefused(ValueError):
    """An edit that breaks a rule, or a file it cannot be written into: ``problems`` says each reason."""

    def __init__(self, problems: list[SProblem]) -> None:
        super().__init__("; ".join(str(problem) for problem in problems))
        self.problems = problems


@dataclass
class SComposed:
    """What an edit writes: every file by game path, which of them are the game's own changed and which are new."""

    files: dict[str, bytes] = field(default_factory=dict)
    changed: list[str] = field(default_factory=list)
    created: list[str] = field(default_factory=list)


def render_widget(spec: SWidgetSpec, level: int = 0, unit: str = UNIT) -> list[str]:
    """A widget to write as lines, in the order the game's files have: names, links, properties, events, children."""
    pad, inner = unit * level, unit * (level + 1)
    lines = [f"{pad}<{spec.kind}>", f"{inner}<PATHID>{escape(spec.path_id)}</PATHID>"]
    lines.append(f"{inner}<UNIQUEID>{spec.uid}</UNIQUEID>")
    lines += [f"{inner}<TEMPLATE_REF_ID>{escape(name)}</TEMPLATE_REF_ID>" for name in spec.templates]
    for name, value in spec.props.items():
        lines += render_element(name, value, unit, level=level + 1)
    if spec.events:
        lines.append(f"{inner}<EVENTLIST>")
        for event in spec.events:
            script = cdata(event.script.replace("\r\n", "\n"))
            deep = inner + unit * 2
            lines += [f"{inner}{unit}<EVENT>", f"{deep}<TYPE>{escape(event.type)}</TYPE>"]
            lines += [f"{deep}<SLOT>{escape(event.slot)}</SLOT>"] if event.slot else []
            lines.append(f"{deep}<SCRIPTABLE/>")
            lines += [f"{deep}<SCRIPT>{script}</SCRIPT>", f"{inner}{unit}</EVENT>"]
        lines.append(f"{inner}</EVENTLIST>")
    for child in spec.children:
        lines += render_widget(child, level + 1, unit)
    return [*lines, f"{pad}</{spec.kind}>"]


def render_file(spec: SWidgetSpec) -> bytes:
    """A new dialog or template as the game's files are: UTF-8 without a byte order mark, CRLF, no final line end."""
    return EOL.join(line.replace("\n", EOL) for line in render_widget(spec)).encode("utf-8")


def widget_spans(document: CXmlText) -> dict[int, list[SSpan]]:
    """The widgets of a file (elements with a ``PATHID``) by ``UNIQUEID``."""
    found: dict[int, list[SSpan]] = {}
    stack = [document.m_root]
    while stack:
        span = stack.pop()
        uid = span.child("UNIQUEID")
        if uid is not None and span.child("PATHID") is not None:
            found.setdefault(int(document.text_of(uid).strip()), []).append(span)
        stack.extend(span.children)
    return found


def _is_widget(span: SSpan) -> bool:
    return span.child("PATHID") is not None


def set_properties(document: CXmlText, span: SSpan, props: dict) -> None:
    """Set each of ``props`` on the element: an existing property gets its text replaced, a new one is inserted; a group
    (a dict) is entered field by field."""
    for name, value in props.items():
        current = span.child(name)
        if current is None:
            _insert_property(document, span, name, value)
        elif isinstance(value, dict):
            if not current.children and document.text_of(current).strip():
                raise CGuiFileError(f"{name} holds a text, not fields")
            set_properties(document, current, value)
        elif document.text_of(current).strip() != value:
            is_script = "<![CDATA[" in document.m_text[current.open_end : current.close_start]
            document.set_text(current, value, is_cdata=is_script)


def _insert_property(document: CXmlText, span: SSpan, name: str, value: object) -> None:
    lines = render_element(name, value, document.m_unit)
    for child in span.children:
        if child.tag in AFTER_PROPERTIES or _is_widget(child):
            document.insert_before(child, lines)
            return
    document.append_child(span, lines)


def _add_widget(document: CXmlText, parent: SSpan, item: SAddition) -> None:
    lines = render_widget(item.widget, 0, document.m_unit)
    if item.after is None:
        document.append_child(parent, lines)
        return
    children = parent.children
    anchor = next(i for i, child in enumerate(children) if _widget_uid(document, child) == item.after)
    if anchor + 1 < len(children):
        document.insert_before(children[anchor + 1], lines)
    else:
        document.append_child(parent, lines)


def _widget_uid(document: CXmlText, span: SSpan) -> int | None:
    uid = span.child("UNIQUEID")
    return int(document.text_of(uid).strip()) if uid is not None else None


def _write_shipped(old: COldGui, edit: SGuiEdit, file: str) -> bytes:
    document = CXmlText(old.read(file))
    spans = widget_spans(document)
    for change in (c for c in edit.changes if c.file == file):
        set_properties(document, spans[change.uid][0], change.props)
    for hiding in (h for h in edit.hidden if h.file == file):
        set_properties(document, spans[hiding.uid][0], {"VISIBLE": "0"})
    for addition in (a for a in edit.additions if a.file == file):
        _add_widget(document, spans[addition.parent][0], addition)
    return document.result()


def compose(edit: SGuiEdit, old: COldGui, index: CGuiIndex | None = None) -> SComposed:
    """The files an edit writes, by game path. Raises ``CGuiRefused`` for a broken rule; an empty edit writes nothing."""
    problems = check_edit(edit, old, index)
    if problems:
        raise CGuiRefused(problems)
    done = SComposed()
    frames: dict[str, list[str]] = {}
    new_files = {item.file: item for item in edit.new_files}
    for file in edit.files():
        try:
            if file in new_files:
                done.files[file] = render_file(new_files[file].widget)
                done.created.append(file)
                if new_files[file].pool:
                    frames.setdefault(new_files[file].pool or "", []).append(new_files[file].widget.path_id)
            else:
                data = _write_shipped(old, edit, file)
                if data != old.read(file):
                    done.files[file] = data
                    done.changed.append(file)
        except CGuiFileError as error:
            raise CGuiRefused([SProblem(file, str(error))]) from error
    if frames:
        done.files[POOLGROUPS] = add_frames(old.read(POOLGROUPS), frames)
        done.changed.append(POOLGROUPS)
    return done
