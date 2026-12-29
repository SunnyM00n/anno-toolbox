"""The dialog that offers the ways a model file can be saved with their reasons: the object builder's and the particle
editor's save dialogs are built on it.

``CWaysDialog`` shows each way (``ways``: items with ``way``, ``is_allowed`` and ``why``; ``titles`` names them), a path
for a new file and what the chosen way writes; a subclass gives ``_plan``. ``m_result_plan`` is the plan chosen.
docs/apps/object-builder.md, "Saving".
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QRadioButton,
    QVBoxLayout,
)

from ...infra.i18n import tr
from ...models.cfg.cfgpatch import NEW


class CWaysDialog(QDialog):
    """The ways a file can be saved with their reasons (``ways``: each with ``way``, ``allowed`` and ``why``; ``titles``
    names them), a path for a new file, and what the chosen way writes (``_plan``, which a subclass gives: a plan with
    ``files``, ``notes`` and ``problems``). ``result_plan`` is the plan chosen. The object builder's and the particle
    editor's save dialogs."""

    def __init__(self, header: str, ways: list, titles: dict, path: str, size_px: tuple[int, int], parent=None,
                 first: int = 0) -> None:  # fmt: skip
        super().__init__(parent)
        self.setWindowTitle(tr("objects.title.save_project"))
        self.m_result_plan, self.m_ways = None, ways
        self.m_group = QButtonGroup(self)
        self.m_path = QLineEdit(path)
        self.m_preview = QPlainTextEdit(readOnly=True)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(header))
        for k, item in enumerate(ways):
            button = QRadioButton(tr(titles[item.way]))
            button.setEnabled(item.is_allowed)
            self.m_group.addButton(button, k)
            lay.addWidget(button)
            why = QLabel(item.why if item.is_allowed else tr("objects.not_open_why", why=item.why), wordWrap=True)
            why.setIndent(24)
            lay.addWidget(why)
            if item.way == NEW:
                lay.addWidget(self.m_path)
        lay.addWidget(self.m_preview)
        buttons = QDialogButtonBox()
        self.m_save_button = buttons.addButton(tr("common.save"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr("common.cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.m_group.idToggled.connect(lambda _id, is_on: is_on and self._show())
        self.m_path.textChanged.connect(lambda _text: self._show())
        if (first_button := self.m_group.button(first)) is not None:  # none when no way is offered
            first_button.setChecked(True)
        self.resize(*size_px)

    def _plan(self, way: str, path: str):
        raise NotImplementedError

    def chosen(self) -> str:
        return self.m_ways[max(0, self.m_group.checkedId())].way

    def _show(self) -> None:
        found = self._plan(self.chosen(), self.m_path.text())
        lines = [tr("objects.writes_path", path=path) for path in found.files] + found.notes
        lines += [tr("objects.cannot_problem", problem=path) for path in found.problems]
        patch = next((content for path, content in found.files.items() if path.endswith(".xml")), b"")
        self.m_preview.setPlainText("\n".join(lines) + ("\n\n" + patch.decode("utf-8") if patch else ""))
        self.m_save_button.setEnabled(not found.problems)

    def _save(self) -> None:
        self.m_result_plan = self._plan(self.chosen(), self.m_path.text())
        self.accept()
