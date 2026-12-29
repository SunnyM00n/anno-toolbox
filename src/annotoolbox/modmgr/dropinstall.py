"""What a drop on the Mods app can install: a folder or a zip file dragged from the file manager. ``installable``
tells the two apart from what is refused; ``CDropWatcher`` takes the drag over the window and hands the drop to the
install the buttons run. ``docs/apps/mod-manager.md`` "Install and remove".
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QEvent, QMimeData, QObject
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QWidget

ZIP_SUFFIX = ".zip"


def local_paths(mime: QMimeData) -> list[Path]:
    """The files and folders on this computer that a drag carries (web addresses and text are not paths)."""
    return [Path(url.toLocalFile()) for url in mime.urls() if url.isLocalFile()]


def installable(paths: list[Path]) -> tuple[list[Path], list[Path]]:
    """``paths`` split into what the install takes (a folder, a ``.zip`` file) and what it does not."""
    taken = [path for path in paths if path.is_dir() or (path.is_file() and path.suffix.lower() == ZIP_SUFFIX)]
    return taken, [path for path in paths if path not in taken]


class CDropWatcher(QObject):
    """An event filter that lets ``window`` take a drag that carries a folder or a zip file, shows ``hint`` while one
    is over it and calls ``dropped(paths)`` on the drop. ``is_open()`` says whether a drop is wanted now."""

    def __init__(
        self, window: QWidget, is_open: Callable[[], bool], dropped: Callable[[list[Path]], None], hint: QWidget
    ) -> None:
        super().__init__(window)
        self.m_is_open, self.m_dropped, self.m_hint = is_open, dropped, hint
        window.setAcceptDrops(True)
        window.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.DragLeave:
            self.m_hint.hide()
        if not isinstance(event, QDropEvent):  # a drag's enter, move and drop are all of this kind
            return False
        if kind == QEvent.Type.Drop:
            self.m_hint.hide()
            self.m_dropped(local_paths(event.mimeData()))
            event.acceptProposedAction()
            return True
        taken, _ = installable(local_paths(event.mimeData()))
        is_wanted = bool(taken) and self.m_is_open()
        self.m_hint.setVisible(is_wanted)
        event.acceptProposedAction() if is_wanted else event.ignore()
        return True
