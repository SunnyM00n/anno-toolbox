from pathlib import Path

import pytest
from tests.ddsfiles import rgba8_dds
from tests.fakes import icon_install

from annotoolbox.sources import textureintake2070
from annotoolbox.sources.icons2070 import CIconTable, cut_icons
from annotoolbox.sources.overlay import CSourceTree

np = pytest.importorskip("numpy")
PIL = pytest.importorskip("PIL.Image")

ICON_FILE_MAP = """<IconFileMap>
  <IconFile><IsGameIcon>1</IsGameIcon><IconFilename>data/graphics/ui/icons/atlas.png</IconFilename>
    <IconWidth>4</IconWidth><IconHeight>4</IconHeight><IconFileID>30</IconFileID></IconFile>
  <IconFile><IsGameIcon>0</IsGameIcon><IconFilename>Tools/x.png</IconFilename>
    <IconWidth>4</IconWidth><IconHeight>4</IconHeight><IconFileID>1000</IconFileID></IconFile>
</IconFileMap>"""

ICONS = """<Icons>
  <i><GUID>10275</GUID><Icons><i><IconFileID>30</IconFileID><IconIndex>5</IconIndex></i></Icons></i>
  <i><GUID>10276</GUID><Icons><i><IconFileID>1000</IconFileID><IconIndex>0</IconIndex></i></Icons></i>
  <i><GUID>10277</GUID><Icons><i><IconFileID>30</IconFileID><IconIndex>99</IconIndex></i></Icons></i>
  <i><GUID>10037</GUID><Icons><i><IconFileID>30</IconFileID></i></Icons></i>
</Icons>"""


@pytest.fixture
def icon_root(tmp_path: Path) -> Path:
    root = tmp_path / "src" / "Data1"
    (root / "data/config/game").mkdir(parents=True)
    (root / "data/config/gui").mkdir(parents=True)
    (root / "data/graphics/ui/icons").mkdir(parents=True)
    (root / "data/config/game/icons.xml").write_text(ICONS)
    (root / "data/config/gui/iconfilemap.xml").write_text(ICON_FILE_MAP)
    # 3 tiles per row (12 px wide), 2 rows: tile 5 is row 1, column 2 -> painted red.
    atlas = PIL.new("RGBA", (12, 8), (0, 0, 0, 0))
    for x in range(8, 12):
        for y in range(4, 8):
            atlas.putpixel((x, y), (255, 0, 0, 255))
    atlas.save(root / "data/graphics/ui/icons/atlas.png")
    return tmp_path / "src"


def test_icon_export(icon_root: Path, tmp_path: Path):
    tree = CSourceTree(icon_root)
    table = CIconTable(tree, tmp_path / "work")
    assert table.lookup(10275) is not None
    assert table.lookup(10276) is None  # tool-only atlas, not a game icon
    assert table.lookup(99999) is None
    out = table.export(10275, tmp_path / "out" / "10275.png", scale=1)
    assert out is not None
    img = PIL.open(out)
    assert img.size == (4, 4) and img.getpixel((1, 1)) == (255, 0, 0, 255)
    assert table.export(10277, tmp_path / "out" / "x.png") is None  # index beyond the atlas
    scaled = table.export(10275, tmp_path / "out" / "big.png", scale=2)
    assert PIL.open(scaled).size == (8, 8)


def test_icon_table_without_files(tmp_path: Path):
    (tmp_path / "Data0" / "data").mkdir(parents=True)
    table = CIconTable(CSourceTree(tmp_path), tmp_path / "work")
    assert table.lookup(1) is None and table.export(1, tmp_path / "x.png") is None


def test_missing_icon_index_is_tile_zero(icon_root: Path, tmp_path: Path):
    """The sawmill's and the Wood good's entries name an atlas and no index: 2070 reads tile 0."""
    table = CIconTable(CSourceTree(icon_root), tmp_path / "work")
    ref = table.lookup(10037)
    assert ref is not None and ref.index == 0
    assert table.export(10037, tmp_path / "out" / "10037.png", scale=1) is not None


def test_an_atlas_without_a_tile_size_is_left_out_not_a_division_by_zero():
    import xml.etree.ElementTree as ET

    from annotoolbox.sources.icons2070 import parse_atlases

    root = ET.fromstring(
        "<M><IconFile><IconFileID>1</IconFileID><IconFilename>a.png</IconFilename><IconWidth>0</IconWidth>"
        "<IconHeight>0</IconHeight></IconFile><IconFile><IconFileID>2</IconFileID><IconFilename>b.png</IconFilename>"
        "<IconWidth>8</IconWidth><IconHeight>8</IconHeight></IconFile></M>"
    )
    assert list(parse_atlases(root)) == [2]


def test_a_part_without_a_context_cuts_the_icons_it_names(tmp_path: Path):
    tree = icon_install(tmp_path / "2070", [335, 350])
    warnings: list[str] = []
    cut = cut_icons(tree, [335, 344, 350, 335], tmp_path / "mod", "anno2070", warnings.append)
    assert cut == {335: "data/anno2070/ui/icons/335.png", 350: "data/anno2070/ui/icons/350.png"} and not warnings
    assert (tmp_path / "mod" / cut[335]).is_file()  # 344 has no icon in the table: left out, no warning
    assert cut_icons(tree, [], tmp_path / "mod", "anno2070", warnings.append) == {}


def test_a_broken_icon_table_is_a_warning_and_no_icons(tmp_path: Path):
    broken = tmp_path / "broken" / "Data1" / "data" / "config" / "gui"
    broken.mkdir(parents=True)
    (broken / "iconfilemap.xml").write_text("<IconFileMap>", encoding="utf-8")
    warnings: list[str] = []
    assert cut_icons(CSourceTree(tmp_path / "broken"), [335], tmp_path / "mod", "anno2070", warnings.append) == {}
    assert "icon table unavailable" in warnings[0]


# A replaced atlas (docs/texture-intake.md, package 1): the same cells, its detail, the same written size.

ATLAS = "data/gui/atlas_0.dds"
CELL = 4
NUMBERED_MAP = (
    "<IconFileMap><IconFile><IsGameIcon>1</IsGameIcon><IconFilename>data/gui/atlas.png</IconFilename>"
    f"<IconWidth>{CELL}</IconWidth><IconHeight>{CELL}</IconHeight><IconFileID>30</IconFileID></IconFile></IconFileMap>"
)
NUMBERED_ICONS = "".join(
    f"<i><GUID>{i}</GUID><Icons><i><IconFileID>30</IconFileID><IconIndex>{i}</IconIndex></i></Icons></i>"
    for i in range(8)
)


def numbered_cells() -> np.ndarray:
    """4 x 2 cells of 4 px, each of its own colour."""
    pixels = np.full((2 * CELL, 4 * CELL, 4), 255, np.uint8)
    for i in range(8):
        pixels[(i // 4) * CELL : (i // 4 + 1) * CELL, (i % 4) * CELL : (i % 4 + 1) * CELL, :3] = (i * 30, 255 - i, 60)
    return pixels


def intake_game(root: Path) -> Path:
    files = {
        "data/config/game/icons.xml": f"<Icons>{NUMBERED_ICONS}</Icons>".encode(),
        "data/config/gui/iconfilemap.xml": NUMBERED_MAP.encode(),
        ATLAS: rgba8_dds(numbered_cells()),
    }
    for key, data in files.items():
        path = root / "data0" / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root


def enlarged_set(root: Path, scale: int = 2) -> Path:
    pixels = np.repeat(np.repeat(numbered_cells(), scale, axis=0), scale, axis=1)
    pixels[1, 1, :3] = (0, 0, 0)  # detail the original has no room for (within the likeness tolerance)
    path = root / ATLAS
    path.parent.mkdir(parents=True)
    path.write_bytes(rgba8_dds(pixels))
    return root


@pytest.fixture
def tables(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from annotoolbox.sources import icons2070

    def decoded(path: Path, work: Path) -> Path:  # texconv's job: the rgba8 file as a PNG
        from annotoolbox.models.textures import ddsdecode

        work.mkdir(parents=True, exist_ok=True)
        out = work / f"{path.stem}.png"
        PIL.fromarray(ddsdecode.CDdsFile(path.read_bytes()).level(0), "RGBA").save(out)
        return out

    monkeypatch.setattr(icons2070, "dds_to_png", decoded)
    root = intake_game(tmp_path / "game")
    replaced = CSourceTree(root, intake=textureintake2070.intake(enlarged_set(tmp_path / "set")))
    assert replaced.texture_scale(ATLAS) == 2
    return CIconTable(CSourceTree(root), tmp_path / "a"), CIconTable(replaced, tmp_path / "b")


def test_a_replaced_atlas_gives_the_same_cells_with_its_detail(tables):
    plain, replaced = tables
    for guid in range(8):
        small, large = plain.tile(guid), replaced.tile(guid)
        assert large.size == (2 * CELL, 2 * CELL) and small.size == (CELL, CELL)
        assert large.getpixel((4, 4)) == small.getpixel((2, 2)), guid
    assert replaced.tile(0).getpixel((1, 1))[:3] == (0, 0, 0)  # the replacement's own texel


def test_an_icon_from_a_replaced_atlas_is_written_at_the_same_size(tables, tmp_path: Path):
    plain, replaced = tables
    for scale in (1, 2, 4):
        first = PIL.open(plain.export(6, tmp_path / "plain.png", scale=scale))
        second = PIL.open(replaced.export(6, tmp_path / "replaced.png", scale=scale))
        assert first.size == second.size == (CELL * scale, CELL * scale)
        assert second.getpixel((CELL * scale // 2,) * 2) == first.getpixel((CELL * scale // 2,) * 2)


def test_without_an_intake_the_written_icon_is_the_games_cell(tables, tmp_path: Path):
    plain, _ = tables
    written = np.asarray(PIL.open(plain.export(5, tmp_path / "plain.png", scale=1)))
    assert np.array_equal(written, numbered_cells()[CELL : 2 * CELL, CELL : 2 * CELL])
