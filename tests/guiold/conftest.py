"""The old interface's fixtures: a synthetic install with a dialog, its templates, backgrounds and texts, and one
with a styled dialog, a button's two states and a font table. The data is in ``guioldfakes``."""

from __future__ import annotations

from pathlib import Path

import pytest

from annotoolbox.sources import gametree

# guiold and its fakes need numpy, which the light install lacks: the fixtures import them, so their tests skip there


@pytest.fixture
def tree(tmp_path: Path):
    from tests.guiold import guioldfakes as fakes

    root = tmp_path / "game"
    for name, data in {
        "menudefinitions/test.dlg": fakes.DIALOG,
        "menudefinitions/__custom_windows.dlg": "<FRAME><PATHID>X</PATHID></FRAME>",
        "menudefinitions/button.tpl": fakes.TEMPLATE,
        "backgrounds/frame.bkg": fakes.tile_background(3, 3),
        "bg2/icon.bg2": fakes.BG2,
        "iconfilemap.xml": fakes.ICON_MAP,
    }.items():
        path = root / fakes.GUI / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
    texts = root / "data/loca/eng/txt/gui.txt"
    texts.parent.mkdir(parents=True)
    texts.write_bytes("# the dialog's texts\n5=Start\n".encode("utf-16"))
    return gametree.loose_tree(root)


@pytest.fixture
def styled(tree, tmp_path: Path):
    from tests.guiold import guioldfakes as fakes

    from annotoolbox.guiold import files

    root = tmp_path / "game"
    gui = fakes.GUI
    for path, data in {gui + "menudefinitions/styled.dlg": fakes.STYLED,
                       gui + "backgrounds/button.bkg": fakes.button_background(),
                       "data/config/texteditor/properties.xml": fakes.PROPERTIES,
                       "data/config/game/icons.xml": fakes.ICONS}.items():  # fmt: skip
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(data, encoding="utf-8")
    texts = "5=Start\n6=<b>Go</b><br />on [PLAYER] <red>now</red>\n"
    (root / "data/loca/eng/txt/gui.txt").write_bytes(texts.encode("utf-16"))
    old = files.COldGui(gametree.loose_tree(root))
    return old, old.dialog(gui + "menudefinitions/styled.dlg")
