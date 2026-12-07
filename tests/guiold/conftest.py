"""The old interface's fixtures: a synthetic install with a dialog, its templates, backgrounds and texts, and one
with a styled dialog, a button's two states and a font table. The data is in ``guioldfakes``."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.guiold.guioldfakes import (
    BG2,
    DIALOG,
    GUI,
    ICON_MAP,
    ICONS,
    PROPERTIES,
    STYLED,
    TEMPLATE,
    button_background,
    tile_background,
)

from annotoolbox.guiold import files
from annotoolbox.sources import gametree


@pytest.fixture
def tree(tmp_path: Path):
    root = tmp_path / "game"
    for name, data in {
        "menudefinitions/test.dlg": DIALOG,
        "menudefinitions/__custom_windows.dlg": "<FRAME><PATHID>X</PATHID></FRAME>",
        "menudefinitions/button.tpl": TEMPLATE,
        "backgrounds/frame.bkg": tile_background(3, 3),
        "bg2/icon.bg2": BG2,
        "iconfilemap.xml": ICON_MAP,
    }.items():
        path = root / GUI / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
    texts = root / "data/loca/eng/txt/gui.txt"
    texts.parent.mkdir(parents=True)
    texts.write_bytes("# the dialog's texts\n5=Start\n".encode("utf-16"))
    return gametree.loose_tree(root)


@pytest.fixture
def styled(tree, tmp_path: Path):
    root = tmp_path / "game"
    for path, data in {GUI + "menudefinitions/styled.dlg": STYLED, GUI + "backgrounds/button.bkg": button_background(),
                       "data/config/texteditor/properties.xml": PROPERTIES,
                       "data/config/game/icons.xml": ICONS}.items():  # fmt: skip
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(data, encoding="utf-8")
    texts = "5=Start\n6=<b>Go</b><br />on [PLAYER] <red>now</red>\n"
    (root / "data/loca/eng/txt/gui.txt").write_bytes(texts.encode("utf-16"))
    old = files.COldGui(gametree.loose_tree(root))
    return old, old.dialog(GUI + "menudefinitions/styled.dlg")
