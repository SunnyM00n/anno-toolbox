"""The UI editor's "Layout checks" dock (Qt): the layout checks run on the open file as the preview placed it, the
findings listed beside the preview's picture with what each judged outlined, and a finding picked outlined in the
preview too.

``CLayoutChecks(window)`` is the dock's widget; ``run`` checks the shown frame off the window's thread, and
``frame_shown`` runs it again after a layout while "After each change" is on. The checks are
``uiengine.framecheck`` (texts past their box, pictures past the frame, pieces over each other) and what is
registered at ``features.UI_CHECKS``. docs/ui-editor.md, "Layout checks".
"""

from __future__ import annotations

import shiboken6
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..infra.i18n import N_, tr, trn
from ..suite import features
from ..suite.background import CBackground
from ..uicore.framerules import SFrameFinding
from ..uiengine import framecheck
from . import phoenixdraw, previewdraw, uihost

TITLE = N_("ui.layout_checks")
PICTURE_WIDTH_PX = 960  # the dock's picture of the frame, made this wide at most
FOUND, PICKED = (230, 80, 60), (255, 200, 40)  # every finding's rectangles; the picked one's
ROLE = Qt.ItemDataRole.UserRole


def run_checks(ctx, files, key: str, root: dict, frame, settings) -> list[SFrameFinding]:
    """Every check of a placed file: the layout's own (``framecheck``, with the recorded values the preview computed
    otherwise), then each one ``features.UI_CHECKS`` holds; one of those that fails is a "failed" row."""
    found = framecheck.frame_findings(ctx, frame) + framecheck.overlap_findings(files, key, frame)
    found += framecheck.recorded_findings(ctx, files, key, frame)
    for spec in features.extensions(features.UI_CHECKS).values():
        if uihost.PHOENIX not in spec.kinds:
            continue
        try:
            found += spec.run(settings, key, root, frame)
        except Exception as error:  # pattern: ok (a registered check's failure, shown as its row)
            found.append(SFrameFinding("failed", f"{tr(spec.title)}: {type(error).__name__}: {error}"))
    return found


class CLayoutChecks(QWidget):
    """The dock's widget over the UI window ``window``: a run button, the "after each change" switch, the findings
    and the picture."""

    counted = Signal()  # the findings were listed anew (the Problems dock counts them in its title)

    def __init__(self, window) -> None:
        super().__init__()
        self.m_window = window
        self.m_findings: list[SFrameFinding] = []
        self.m_picture: QPixmap | None = None
        self.m_frame_size = (1.0, 1.0)
        self._m_is_running, self._m_should_run_again = False, False
        self._m_background = CBackground(self)
        run = QPushButton(tr("ui.layout_checks_run"))
        run.clicked.connect(self.run)
        self.m_auto = QCheckBox(tr("ui.layout_checks_after_change"))
        self.m_auto.setChecked(bool(window.settings.apps.get("ui", {}).get("checks_after_change", False)))
        self.m_auto.toggled.connect(self._auto_toggled)
        self.m_state = QLabel(tr("ui.layout_checks_not_run"))
        self.m_list = QTreeWidget()
        self.m_list.setHeaderLabels([tr("ui.layout_checks_kind"), tr("ui.layout_checks_finding")])
        self.m_list.currentItemChanged.connect(lambda item, _old: self._picked(item))
        self.m_view = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.m_view.setMinimumSize(200, 120)
        row = QHBoxLayout()
        for part in (run, self.m_auto, self.m_state):
            row.addWidget(part)
        row.addStretch(1)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(self.m_list)
        split.addWidget(self.m_view)
        split.setSizes([500, 400])
        lay = QVBoxLayout(self)
        lay.addLayout(row)
        lay.addWidget(split)

    def _auto_toggled(self, is_on: bool) -> None:
        self.m_window.settings.apps.setdefault("ui", {})["checks_after_change"] = is_on
        if is_on:
            self.run()

    def frame_shown(self) -> None:
        """The preview shows a new frame: check it while "After each change" is on, and not in Play mode (a hover
        places the file again)."""
        play = getattr(self.m_window, "play", None)
        if self.m_auto.isChecked() and not (play is not None and play.m_active):
            self.run()

    def run(self) -> None:
        """Check the shown frame off the window's thread; one run at a time, a run asked for meanwhile follows it."""
        window = self.m_window
        if window.doc is None or window.m_frame is None or window.m_ctx is None:
            self.m_state.setText(tr("ui.layout_checks_nothing_open"))
            return
        if self._m_is_running:
            self._m_should_run_again = True
            return
        self._m_is_running, self._m_should_run_again = True, False
        self.m_state.setText(tr("ui.layout_checks_running"))
        ctx, files, frame = window.m_ctx, window.game.m_files, window.m_frame
        key, root, settings = window.doc.m_key, window.doc.m_root, window.settings
        size_px = previewdraw.picture_size(frame.size, min(1.0, PICTURE_WIDTH_PX / max(frame.size[0], 1.0)))
        request = previewdraw.SDrawRequest(
            frame, window.m_pictures, size_px, phoenixdraw.DRAWING, world=window.preview.m_world
        )
        backend = window.preview.m_backend

        def work():
            found = run_checks(ctx, files, key, root, frame, settings)
            return found, previewdraw.draw(request, backend)[0], frame.size

        window._when_idle(lambda: self._m_background.run(work, self._done, window.m_is_layout_synchronous))

    def _done(self, result) -> None:
        if not shiboken6.isValid(self):
            return
        self._m_is_running = False
        if isinstance(result, Exception):
            self.m_state.setText(tr("ui.layout_checks_failed", error=result))
        else:
            self.m_findings, image, self.m_frame_size = result
            self.m_picture = QPixmap.fromImage(image)
            self._fill()
        if self._m_should_run_again:
            self.run()

    def _fill(self) -> None:
        shown = [found for found in self.m_findings if found.check != "note"]
        self.m_list.clear()
        for found in shown:
            item = QTreeWidgetItem([found.check, found.message])
            item.setData(0, ROLE, found)
            self.m_list.addTopLevelItem(item)
        self.m_list.resizeColumnToContents(0)
        self.m_state.setText(trn("ui.layout_checks_n", len(shown)) if shown else tr("ui.layout_checks_clean"))
        self._show_picture(None)
        self.counted.emit()

    def _picked(self, item: QTreeWidgetItem | None) -> None:
        """A finding picked: its rectangles outlined on the dock's picture and in the preview."""
        found = item.data(0, ROLE) if item is not None else None
        self._show_picture(found)
        preview = self.m_window.preview
        preview.m_overlay = [(rect, PICKED) for rect in found.where] if found is not None else []
        preview.update()

    def _show_picture(self, picked: SFrameFinding | None) -> None:
        """The frame's picture with every finding's rectangles, the picked one's brighter, fitted to the dock."""
        if self.m_picture is None:
            self.m_view.clear()
            return
        pixmap = self.m_picture.copy()
        painter = QPainter(pixmap)
        scale_x = pixmap.width() / max(self.m_frame_size[0], 1.0)
        scale_y = pixmap.height() / max(self.m_frame_size[1], 1.0)
        for found in self.m_findings:
            color = PICKED if found is picked else FOUND
            painter.setPen(QPen(QColor(*color), 3 if found is picked else 1))
            for x0, y0, x1, y1 in found.where:
                painter.drawRect(QRectF(x0 * scale_x, y0 * scale_y, (x1 - x0) * scale_x, (y1 - y0) * scale_y))
        painter.end()
        shown = pixmap.scaled(self.m_view.size(), Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)  # fmt: skip
        self.m_view.setPixmap(shown)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        current = self.m_list.currentItem()
        self._show_picture(current.data(0, ROLE) if current is not None else None)


def install(window) -> CLayoutChecks:
    """The window's dock widget (``window.layout_checks``); ``uiframe.build`` makes its dock."""
    window.layout_checks = CLayoutChecks(window)
    return window.layout_checks
