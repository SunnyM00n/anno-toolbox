"""The "Layout checks" dock of a UI source's page (Qt): the shared layout checks over the open file's draw list, and the
pixel comparison with a screenshot of the game.

``CSourceChecks(page)`` is the dock's widget over a page that has ``findings()`` and ``compare(rgb)`` (``IChecked``:
the old interface's and the Flash editor's): ``run`` lists the findings, ``compare_file`` holds the open file against
a picture. docs/ui/old-gui.md, "Checks and comparison".
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..infra.i18n import N_, tr, trn
from ..uicore import pixelcompare
from ..uicore.framerules import SFrameFinding

TITLE = N_("ui.layout_checks")


class IChecked(Protocol):
    """A page the dock checks: the findings of what it shows, and it held against a screenshot (None: nothing open or
    not the shape of the screenshot)."""

    def findings(self) -> list[SFrameFinding]: ...

    def compare(self, game: np.ndarray) -> pixelcompare.SPixelReport | None: ...


def read_rgb(path: Path | str) -> np.ndarray | None:
    """A picture file as an 8-bit rgb array; None where it cannot be read."""
    image = QImage(str(path))
    if image.isNull():
        return None
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    texels = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())
    return texels[:, : 3 * image.width()].reshape(image.height(), image.width(), 3).copy()


class CSourceChecks(QWidget):
    """The dock's widget: a run button, the findings and the comparison with a screenshot."""

    def __init__(self, page: IChecked | None) -> None:
        super().__init__()
        self.m_page = page
        run = QPushButton(tr("ui.layout_checks_run"))
        run.clicked.connect(self.run)
        compare = QPushButton(tr("ui.source_checks_compare"))
        compare.clicked.connect(self._ask_screenshot)
        self.m_state = QLabel(tr("ui.layout_checks_not_run"))
        self.m_list = QTreeWidget()
        self.m_list.setHeaderLabels([tr("ui.layout_checks_kind"), tr("ui.layout_checks_finding")])
        row = QHBoxLayout()
        for part in (run, compare, self.m_state):
            row.addWidget(part)
        row.addStretch(1)
        lay = QVBoxLayout(self)
        lay.addLayout(row)
        lay.addWidget(self.m_list)

    def run(self) -> None:
        """List the findings of the open dialog."""
        self.m_list.clear()
        found = self.m_page.findings() if self.m_page is not None else []
        for finding in found:
            QTreeWidgetItem(self.m_list, [finding.check, finding.message])
        self.m_state.setText(trn("ui.layout_checks_n", len(found)) if found else tr("ui.layout_checks_clean"))

    def compare_file(self, path: Path | str) -> pixelcompare.SPixelReport | None:
        """Hold the dialog against a screenshot; each element's verdict is listed, the share said."""
        game = read_rgb(path)
        report = self.m_page.compare(game) if game is not None and self.m_page is not None else None
        self.m_list.clear()
        if report is None:
            self.m_state.setText(tr("ui.source_checks_not_comparable"))
            return None
        for result in report.compared:
            verdict = (
                tr("ui.source_checks_ok")
                if result.is_passed
                else tr("ui.source_checks_differs", color=result.color_delta, edges=result.edge_share)
            )
            QTreeWidgetItem(self.m_list, [result.box.name, verdict])
        self.m_state.setText(tr("ui.source_checks_compared", share=report.share, count=len(report.compared)))
        return report

    def _ask_screenshot(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(self, tr("ui.source_checks_compare"))
        if path:
            self.compare_file(path)
