"""The Islands app's keyboard and mouse page (Help > Keyboard and mouse, F1): every key and mouse control of the 3D view
and the window in a table, by section. The rows are plain data (``rows``), so a test can check that each control is on it.
"""

from __future__ import annotations

from html import escape

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

from ...infra.i18n import N_, tr
from ..modes import TOOL_LETTERS, palette_action

# each row is "keys<TAB>what it does"
CAMERA = (
    N_("islands.keys.orbit"),
    N_("islands.keys.pan"),
    N_("islands.keys.zoom"),
    N_("islands.keys.arrows"),
    N_("islands.keys.lift"),
)
EDITING = (
    N_("islands.keys.click"),
    N_("islands.keys.box"),
    N_("islands.keys.gizmo"),
    N_("islands.keys.focus"),
    N_("islands.keys.deselect"),
    N_("islands.keys.delete"),
    N_("islands.keys.duplicate"),
    N_("islands.keys.turn_model"),
    N_("islands.keys.brush"),
)
WINDOW = (
    N_("islands.keys.save"),
    N_("islands.keys.undo"),
    N_("islands.keys.help"),
)


def rows(tool_names: dict[str, str]) -> list[tuple[str, list[tuple[str, str]]]]:
    """The page as (section title, [(keys, what it does)]); ``tool_names`` maps each tool to its name."""
    tools = [(letter, tool_names.get(tool, tool)) for tool, letter in TOOL_LETTERS.items()]

    def split(ids) -> list[tuple[str, str]]:
        return [tuple(tr(string_id).split("\t", 1)) for string_id in ids]  # type: ignore[misc]

    return [
        (tr("islands.keys.tools"), tools),
        (tr("islands.keys.camera"), split(CAMERA)),
        (tr("islands.keys.editing"), split(EDITING)),
        (tr("islands.keys.window"), split(WINDOW)),
    ]


def page_html(sections: list[tuple[str, list[tuple[str, str]]]]) -> str:
    out = []
    for title, entries in sections:
        out.append(f"<h3>{escape(title)}</h3><table cellspacing='4'>")
        out += [f"<tr><td><b>{escape(keys)}</b></td><td>{escape(text)}</td></tr>" for keys, text in entries]
        out.append("</table>")
    return "".join(out)


def show_keys(window) -> None:
    """Open the page over ``window`` (the tool names are its palette's)."""
    names = {tool: window.m_actions[palette_action(tool)].text().replace("&", "") for tool in TOOL_LETTERS}
    dialog = QDialog(window)
    dialog.setWindowTitle(tr("islands.keys.title"))
    dialog.resize(560, 640)
    layout = QVBoxLayout(dialog)
    browser = QTextBrowser()
    browser.setHtml(page_html(rows(names)))
    browser.setAccessibleName(tr("islands.keys.title"))
    layout.addWidget(browser)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    window.m_keys_dialog = dialog
    dialog.open()
