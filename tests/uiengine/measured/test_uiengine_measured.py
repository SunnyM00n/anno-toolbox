"""The 117 preview's measured values (uiengine/measured): every record says where it was read from and what would
replace it, the code reads them there, and switching an area off changes what rests on it (docs/evidence.md section 2).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from annotoolbox.uicore import linebreak
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uiengine import listlayout, measured, pictures, placeholders, textmarkup
from annotoolbox.uiengine.measured import listrules, textrules


@pytest.fixture(autouse=True)
def _all_on():
    yield
    measured.reset()


def test_every_record_names_its_source_date_build_and_open_question():
    idents = [record.ident for record in measured.ENTRIES]
    assert len(idents) == len(set(idents))
    for record in measured.ENTRIES:
        assert record.area in measured.AREAS, record.ident
        assert record.source and record.question, record.ident
        assert re.fullmatch(r"2026-\d\d-\d\d", record.date), record.ident
        assert re.match(r"\d{9}", record.build), record.ident
        assert record.neutral != record.value, record.ident


def test_an_area_switched_off_gives_the_neutral_values_and_comes_back():
    assert measured.value("lists.grid_one_line_more") == 1 and measured.value("text.atoms_leading") == 1.2
    with measured.without("lists"):
        assert measured.value("lists.grid_one_line_more") == 0 and measured.off() == ("lists",)
        assert measured.value("text.atoms_leading") == 1.2  # another area stays on
    assert measured.value("lists.grid_one_line_more") == 1 and measured.off() == ()
    with pytest.raises(KeyError):
        measured.switch_off("grids")
    with pytest.raises(KeyError):
        measured.value("lists.nothing")


def test_the_grid_rests_on_measured_values():
    """Measured from the running game, 2026-12-01; open: the scroll types' placing."""
    inputs = {listlayout.GRID_ROWS: 1, listlayout.GRID_COLUMNS: 2, listlayout.REVERSED: True}
    sizes = [(10.0, 10.0), (30.0, 10.0), (20.0, 10.0)]
    measured_places = listrules.grid_offsets(inputs, sizes)
    with measured.without("lists"):
        assert listrules.grid_offsets(inputs, sizes) != measured_places
        assert listrules.made_count(inputs, 9) == 9
        assert listrules.first_visible({listlayout.FIRST_VISIBLE: 3}, 9) == 0
    assert listrules.made_count(inputs, 9) == 2


def test_a_wheels_groups_and_a_tab_lists_first_entry_rest_on_measured_values():
    """Measured: one wheel (the minimap's) and 21 tab lists; open: RadialGroupLayout's code, the TabElement code."""
    groups = ((0, 2, 0, 5.0, 5.0, 0.0),)
    grouped = listrules.sectors("radial-wheel", {}, 4, groups)
    assert grouped != listrules.sectors("radial-wheel", {}, 4)
    flag = f"scene/{listlayout.ELEMENT:08x}/00000001"
    assert placeholders.selection_for("IsSelected", flag) is True
    with measured.without("lists"):
        assert listrules.sectors("radial-wheel", {}, 4, groups) == listrules.sectors("radial-wheel", {}, 4)
        assert placeholders.selection_for("IsSelected", flag) is False


def test_a_placed_files_corner_rests_on_a_measured_value():
    """Measured from one dump of the options scene; open: the root's rule."""
    assert measured.value("layout.fixed_to_parent_ignores_window")
    with measured.without("layout"):
        assert not measured.value("layout.fixed_to_parent_ignores_window")


def test_a_stand_in_pictures_folders_are_our_own_choice_not_a_record():
    assert "layout.stand_in_icon_folders" not in {record.ident for record in measured.ENTRIES}
    assert pictures.ICON_FOLDERS[-1][0] == "" and pictures.ICON_FOLDERS[-1][1]  # any other name has folders too


def test_text_breaking_takes_117s_rules_and_the_ablation_changes_them():
    """Measured with the text probe; open: the text layout."""
    face = linebreak.estimate(10.0)
    style = STextStyle(size=10.0, cut="ellipsis")
    assert linebreak.lay_out("abcdefghij", style, 30.0, 0.0, face, textrules.break_rules()).lines[0].endswith("...")
    assert textmarkup.parse("<Pfeift>x").plain == "<Pfeift>x"
    with measured.without("text"):
        cut = linebreak.lay_out("abcdefghij", style, 30.0, 0.0, face, textrules.break_rules()).lines[0]
        assert cut.endswith(chr(0x2026))
        assert textmarkup.parse("<Pfeift>x").plain == "x"
        assert textrules.sized(1, 100.0, 20.0) == 100.0
    assert textrules.sized(1, 100.0, 20.0) == 20.0


PACKAGE = Path(measured.__file__).parent


def test_every_record_is_read_by_the_code():
    """A record no code reads switches nothing off: an ablation run would claim to cover a rule it does not."""
    code = "".join(path.read_text(encoding="utf-8") for path in PACKAGE.parent.rglob("*.py")
                   if path.parent != PACKAGE or path.name.endswith("rules.py"))  # fmt: skip
    assert [record.ident for record in measured.ENTRIES if f'"{record.ident}"' not in code] == []


def test_no_module_of_the_registry_imports_inside_a_function():
    for path in PACKAGE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef):
                inside = [child for child in ast.walk(node) if isinstance(child, (ast.Import, ast.ImportFrom))]
                assert not inside, f"{path.name}: {node.name}"
