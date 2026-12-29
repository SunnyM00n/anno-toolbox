"""A label's text edited in place in the UI editor's window (Qt): the editor opened over the selected label, what a
commit writes (a text line of the project, the label's stored text, or nothing), and the project's lines shown in
the preview.

``install(window)`` wires it; ``begin(window, path)`` opens the editor for the selected label; ``load_lines`` puts
the project's lines over the game's when a game opens. The decision is ``uiengine.labeledit``, the line's writer the
core's ``suite.textlines``. docs/apps/ui-editor.md, "Editing a text in place".
"""

from __future__ import annotations

from PySide6.QtCore import QRect

from ..infra.i18n import tr
from ..suite import textlines
from ..suite.document.undo import SCommand
from ..uiengine import gamelanguages, labeledit, labels
from ..uiengine.labeledit import ETextTarget, STextTarget
from . import designselect, textoverlay


def install(window) -> None:
    """The preview's request for an edit goes to ``begin``; the window hears of every text line written."""
    window.m_is_writing_line = False  # the window's own write of a line is under way: its undo step lays out
    window.m_line_listener = lambda game, language, key: _line_written(window, game, language, key)
    textlines.listen(window.m_line_listener)
    window.preview.edit_text.connect(lambda path: begin(window, path))


def close(window) -> None:
    """The window closes: it no longer hears of the lines."""
    textlines.unlisten(window.m_line_listener)


def load_lines(window) -> None:
    """Put the open project's lines over the open game's in the preview (nothing where no app answers for them, or
    the project's file does not read: the status bar says why)."""
    if window.game is None:
        return
    try:
        found = textlines.lines(window.project(), window.game.m_key)
    except textlines.CTextLineError as error:
        window.statusBar().showMessage(str(error))
        return
    window.game.m_files.set_line_edits({language: _by_number(lines) for language, lines in found.items()})


def _by_number(lines: dict[str, str]) -> dict[int, str]:
    """A language's lines by their number (a text id that is none names no line of a label)."""
    out = {}
    for key, text in lines.items():
        try:
            out[int(key)] = text
        except ValueError:
            continue
    return out


def _line_written(window, game: str, language: str, key: str) -> None:
    """A line of the project was written: the preview takes the project's lines again and places again what read
    that line; another app's write lays out too (the window's own does with its undo step)."""
    if window.game is None or window.game.m_key != game or window.m_ctx is None:
        return
    is_own = window.m_is_writing_line

    def take() -> None:
        load_lines(window)
        if key.lstrip("-").isdigit():
            window.m_ctx.m_memo.forget((labels.LINE, int(key)))
        if not is_own:
            window._redraw()

    window._when_idle(take)


def begin(window, path) -> None:
    """Open the editor over the selected label ``path`` (a double click, F2 or Enter in the preview): for a text a
    binding writes the note instead; nothing for another element or while the label's file is still being read."""
    element, doc = window.m_selected, designselect.edited_doc(window)
    area = window.preview.m_pick.m_areas.by_path.get(path)
    if window.m_selection.path != path or element is None or element.kind != "label" or area is None:
        return
    if doc is None or window.m_ctx is None:  # the entered file is still being read as a document
        window.statusBar().showMessage(tr("ui.opening_name", name=element.name))
        return
    found = labeledit.target(window.m_ctx, element.node, area.values)
    if found.kind is ETextTarget.BOUND:
        note = textoverlay.CBoundNote(window.preview)
        note.sample_asked.connect(lambda: window.show_dock("Preview data"))
        note.binding_asked.connect(lambda: window.show_dock("Bindings"))
        _show(window, note, area)
        return
    if found.kind is ETextTarget.LINE and not textlines.available():
        window.statusBar().showMessage(tr("ui.text_line_needs_texts_app", id=found.line))
        return
    chip = ""
    if found.kind is ETextTarget.LINE:
        chip = tr("ui.text_line_chip", id=found.line, language=gamelanguages.title(found.language))
    style = labels.text_style(window.m_ctx, element.node, area.values or {})
    editor = textoverlay.CTextEditor(window.preview, found.text, chip, style.is_wrapping)
    editor.committed.connect(lambda text: commit(window, found, element.node, doc, text))
    _show(window, editor, area)


def _show(window, widget, area) -> None:
    """Lay ``widget`` over the area's rectangle in the preview and start it."""
    view = window.preview
    left, top, right, bottom = area.bounds
    box = QRect(
        round(view.m_offset.x() + left * view.m_zoom),
        round(view.m_offset.y() + top * view.m_zoom),
        round((right - left) * view.m_zoom),
        round((bottom - top) * view.m_zoom),
    )
    textoverlay.place(widget, box, view.rect())
    view.m_text_overlay = widget
    widget.start()


def commit(window, found: STextTarget, node: dict, doc, text: str) -> None:
    """Write what was typed: nothing for an unchanged text; the label's ``Text`` as an edit of its file; a line into
    the project as one undo step of that file's stack that changes nothing the file saves. One layout follows."""
    if text == found.text:
        return
    if found.kind is ETextTarget.TEXT:
        window._edit(lambda edited: edited.set_field(node, "Text", text), doc)
    elif found.kind is ETextTarget.LINE and found.line is not None:
        _write_line(window, found, doc, text)


def _write_line(window, found: STextTarget, doc, text: str) -> None:
    project, game, key = window.project(), window.game.m_key, str(found.line)
    game_text = window.game.m_files.game_texts(found.language).get(found.line)
    wanted = labeledit.line_to_write(game_text, text)

    def put(value: str | None) -> str | None:
        window.m_is_writing_line = True
        try:
            return textlines.write(project, game, found.language, key, value)
        finally:
            window.m_is_writing_line = False

    def step(edited) -> None:
        before = put(wanted)  # ``CTextLineError`` (a ``ValueError``): said as an edit that was not made
        label = tr("ui.undo_text_line", id=key)
        edited.m_undo.push(SCommand(label, lambda: put(before), lambda: put(wanted), is_neutral=True))
        window.statusBar().showMessage(tr("ui.text_line_written", id=key, language=found.language))

    window._edit(step, doc)
