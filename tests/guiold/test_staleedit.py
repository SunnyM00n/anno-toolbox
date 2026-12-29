"""A dialog edit without what the install has no place for: a gone widget or file is left out with a line, the rest stays."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from tests.guiold.test_stagetext2070 import DIALOG, PATH

from annotoolbox.guiold import files, staleedit
from annotoolbox.guiold.guiedit2070 import SChange, SGuiEdit, SHiding
from annotoolbox.sources import gametree

GONE_FILE = "data/config/gui/menudefinitions/gone.dlg"


@pytest.fixture
def old(tmp_path):
    path = tmp_path / PATH
    path.parent.mkdir(parents=True)
    path.write_text(DIALOG, encoding="utf-8")
    return files.COldGui(gametree.loose_tree(tmp_path))


def test_a_gone_widget_or_file_is_left_out_with_a_line_and_the_rest_stays(old):
    edit = SGuiEdit(
        [SChange(PATH, 2, {"TEXT": "A"}, ""), SChange(PATH, 99, {"TEXT": "B"}, ""), SChange(GONE_FILE, 2, {}, "")],
        hidden=[SHiding(PATH, 3, ""), SHiding(PATH, 98, "")],
    )
    kept, left = staleedit.current(old, edit)
    assert [(c.file, c.uid) for c in kept.changes] == [(PATH, 2)] and [h.uid for h in kept.hidden] == [3]
    assert len(left) == 3 and "widget 99" in left[0] and "no such file" in left[1] and "widget 98" in left[2]
    assert len(edit.changes) == 3  # the given edit is not changed


def test_an_edit_with_nothing_stale_is_the_same_and_says_nothing(old):
    edit = SGuiEdit([SChange(PATH, 2, {"TEXT": "A"}, "")])
    kept, left = staleedit.current(old, edit)
    assert kept.changes == edit.changes and left == []
