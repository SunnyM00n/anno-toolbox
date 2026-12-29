"""A view model in a tab of its own in the UI editor's window (Qt): the project's fields of ours shown alone under the
document tabs, with no preview, by the same page as the View model tab of the dock (``modelpage.CWiringPage``).

``open_tab(window)`` adds the tab of the open file, ``tabs`` lists them for the tab strip, ``show``/``leave`` put the page
in front of the canvas and back, ``forget`` drops a file's tab when the file closes. The page declares and removes fields
(a declared field becomes a custom property of the tab's file); it changes nothing else. docs/apps/ui-editor.md,
"The view model".
"""

from __future__ import annotations

from ..infra.i18n import tr
from . import modelpage

PREFIX = "model:"


def key_of(file_key: str) -> str:
    return PREFIX + file_key


def is_tab(key: str) -> bool:
    return key.startswith(PREFIX)


def file_of(key: str) -> str:
    return key[len(PREFIX) :]


def install(window) -> None:
    """The page, put in the canvas column and hidden; the tabs kept by the window."""
    window.m_model_tabs = {}  # a tab's key -> the title of its file
    window.m_model_front = None
    page = window.model_tab_page = modelpage.CWiringPage()
    page.set_in_tab()
    page.hide()
    window.canvas_page.layout().insertWidget(1, page, 1)
    page.declare.connect(lambda: modelpage.declare(window, "", _doc(window)))
    page.remove.connect(lambda name: modelpage._changed(window, lambda: window.m_own_model.remove(name)))
    page.request.connect(lambda name: modelpage.copy_request(window, name))


def _doc(window):
    key = window.m_model_front
    return window.m_docs.get(file_of(key)) if key else None


def open_tab(window) -> None:
    """The view model of the open file in a tab of its own, brought to the front."""
    if window.doc is None or window.game is None:
        return
    key = key_of(window.doc.m_key)
    window.m_model_tabs[key] = window.game.m_files.title(window.doc.m_key)
    show(window, key)


def tabs(window) -> list[tuple[str, str, str, bool]]:
    """The tabs for the strip: key, title, tool tip and the unkept mark (none: it holds no file of its own)."""
    return [
        (key, tr("ui.model_tab_title", name=title), tr("ui.model_tab_tip"), False)
        for key, title in window.m_model_tabs.items()
    ]


def show(window, key: str) -> None:
    """The page in front of the canvas, filled; the tab strip stays."""
    if key not in window.m_model_tabs:
        return
    window.m_model_front = key
    layout = window.canvas_page.layout()
    window.m_model_hidden = []
    for index in range(layout.count()):
        widget = layout.itemAt(index).widget()
        if (
            widget is not None
            and widget not in (window.doc_tabs, window.model_tab_page)
            and widget.isVisibleTo(window.canvas_page)
        ):
            window.m_model_hidden.append(widget)
            widget.hide()
    window.model_tab_page.show()
    modelpage.refresh(window)
    window.centre.setCurrentWidget(window.canvas_page)
    from . import doctabs

    doctabs.refresh(window)


def leave(window) -> None:
    """A file came to the front: the canvas is back and the page hidden."""
    if window.m_model_front is None:
        return
    window.m_model_front = None
    window.model_tab_page.hide()
    for widget in window.m_model_hidden:
        widget.show()
    window.m_model_hidden = []


def close(window, key: str) -> None:
    """The tab is closed; when it was in front, its file's canvas is."""
    window.m_model_tabs.pop(key, None)
    if window.m_model_front == key:
        leave(window)
        if window.doc is not None:
            window.open_file(window.doc.m_key)
    from . import doctabs

    doctabs.refresh(window)


def forget(window, file_key: str) -> None:
    """The file closed: the tab of its view model goes with it."""
    if key_of(file_key) in window.m_model_tabs:
        close(window, key_of(file_key))
