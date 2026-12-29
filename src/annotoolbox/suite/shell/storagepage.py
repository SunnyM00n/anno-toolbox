"""The Storage page of the settings (docs/build-cache.md, "The Storage page"): where the Toolbox keeps what it builds,
how much each group takes (counted off the window's thread), Clear per group after a question, Rebuild for a game and the
cap on pictures and models. ``page(settings)`` is the widget; ``suite/shell/settingsdialog`` adds it as a tab.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...infra import keptclean, keptinfo, keptplace, keptservice
from ...infra.i18n import N_, tr, trn
from ...othergames import installs
from ..background import CBackground
from . import cachestatus

TAB_TITLE = N_("settings.page.storage")  # an id: the settings dialog shows it with ``tr``
GROUP_LABELS = {
    keptinfo.INDEXES: N_("settings.storage_indexes"),
    keptinfo.PICTURES: N_("settings.storage_pictures"),
    keptinfo.MODELS: N_("settings.storage_models"),
    keptinfo.SHADERS: N_("settings.storage_shaders"),
}  # ids, shown with ``tr``
CAP_RANGE_GB = (1, 1000)  # [I] what the cap's box accepts


class CStoragePage(QWidget):
    """The page: its rows, the counts and the buttons (module docstring)."""

    def __init__(self, settings, parent=None) -> None:
        super().__init__(parent)
        self.m_settings = settings
        self.m_sizes: dict[str, QLabel] = {}
        self.m_clear: dict[str, QPushButton] = {}
        self.m_background = CBackground(self)
        form = QFormLayout(self)
        where = QLabel(str(keptplace.toolbox_root()))
        where.setWordWrap(True)
        where.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        open_folder = QPushButton(tr("settings.storage_open_folder"))
        open_folder.clicked.connect(lambda _checked=False: self.open_folder())
        row = QHBoxLayout()
        row.addWidget(where, 1)
        row.addWidget(open_folder)
        form.addRow(tr("settings.storage_location"), row)
        for group, label_id in GROUP_LABELS.items():
            size = QLabel(tr("settings.storage_counting"))
            clear = QPushButton(tr("settings.storage_clear"))
            clear.clicked.connect(lambda _checked=False, group=group: self.clear(group))
            line = QHBoxLayout()
            line.addWidget(size, 1)
            line.addWidget(clear)
            form.addRow(tr(label_id), line)
            self.m_sizes[group], self.m_clear[group] = size, clear
        self.m_cap = QSpinBox()
        self.m_cap.setRange(*CAP_RANGE_GB)
        self.m_cap.setSuffix(" GB")  # i18n: ok (a unit)
        self.m_cap.setValue(int(getattr(settings, "cache_cap_gb", 10)))
        self.m_cap.valueChanged.connect(self._set_cap)
        form.addRow(tr("settings.storage_cap"), self.m_cap)
        hint = QLabel(tr("settings.storage_cap_hint"))
        hint.setWordWrap(True)
        form.addRow("", hint)
        self.m_game = QComboBox()
        for key, game in installs.GAMES.items():
            if getattr(settings, key, ""):
                self.m_game.addItem(game.name, key)
        rebuild = QPushButton(tr("settings.storage_rebuild"))
        rebuild.setEnabled(self.m_game.count() > 0)
        rebuild.clicked.connect(lambda _checked=False: self.rebuild(self.m_game.currentData()))
        line = QHBoxLayout()
        line.addWidget(self.m_game, 1)
        line.addWidget(rebuild)
        form.addRow(tr("settings.storage_rebuild_label"), line)
        self.refresh()

    def refresh(self) -> None:
        """Count again, off the window's thread."""
        workspace = getattr(self.m_settings, "workspace", "") or None

        self.m_background.run(lambda: keptinfo.sizes(workspace), self._counted)

    def _counted(self, found) -> None:
        if isinstance(found, Exception):  # a folder that cannot be read: the counts stay as they were
            return
        for group, label in self.m_sizes.items():
            size = found[group]
            label.setText(
                tr("settings.storage_size", size=cachestatus.size_text(size.size_bytes), files=f"{size.files:,}")
            )

    def open_folder(self) -> None:
        folder = keptplace.toolbox_root()
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def clear(self, group: str) -> None:
        """Delete a group after the question; a file in use stays, is named and goes at the next start."""
        title = tr(GROUP_LABELS[group])
        if (
            QMessageBox.question(self, title, tr("settings.storage_clear_question", group=title))
            != QMessageBox.StandardButton.Yes
        ):
            return
        workspace = getattr(self.m_settings, "workspace", "") or None
        self.m_clear[group].setEnabled(False)  # deleting thousands of files must not hold the window

        self.m_background.run(lambda: keptinfo.clear_group(group, workspace), lambda done: self._cleared(group, done))

    def _cleared(self, group: str, done) -> None:
        self.m_clear[group].setEnabled(True)
        if isinstance(done, Exception):
            QMessageBox.warning(self, tr(GROUP_LABELS[group]), str(done))
            return
        title = tr(GROUP_LABELS[group])
        text = tr("settings.storage_cleared", size=cachestatus.size_text(done.freed_bytes))
        if done.busy:
            text += "\n" + trn("settings.storage_busy", len(done.busy), first=done.busy[0])
        QMessageBox.information(self, title, text)
        self.refresh()

    def rebuild(self, game: str) -> None:
        """Drop a game's entries and build them ahead again (the removal off the window's thread)."""
        folder = Path(getattr(self.m_settings, game, ""))
        record = installs.GAMES[game]
        place = record.place(folder)

        def work() -> None:
            if place is not None:
                keptclean.remove(
                    [
                        keptclean.SUnused(path, 0, "older build")
                        for path in keptclean.subfolders(place.install_folder)
                        if path.name != "ui"
                    ]
                )
            keptservice.build_ahead(game, folder)

        self.m_background.run(work, lambda _result: self.refresh())

    def _set_cap(self, value: int) -> None:
        self.m_settings.cache_cap_gb = value


def page(settings, parent=None) -> QWidget:
    """The Storage tab's widget."""
    holder = QWidget(parent)
    layout = QVBoxLayout(holder)
    layout.addWidget(CStoragePage(settings, holder))
    layout.addStretch(1)
    return holder
