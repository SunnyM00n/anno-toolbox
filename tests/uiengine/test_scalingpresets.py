"""The interface size presets: read from the asset's own layout (names and order from the file, none typed in the code), and
changed by a mod's ModOps by the loader's rules; a preset cannot be added."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from tests.sources.sourcesfakes import fake_mod

from annotoolbox.uiengine import scalingpresets

SIX = (("MonitorSmall", "0.88"), ("MonitorMedium", "1"), ("MonitorBig", "1.125"), ("TelevisionSmall", "1.25"),
       ("TelevisionMedium", "1.375"), ("TelevisionBig", "1.5"))  # fmt: skip


def asset(rows=SIX) -> ET.Element:
    items = "".join(f"<{name}><Value>{value}</Value></{name}>" for name, value in rows)
    return ET.fromstring(
        "<Asset><Template>UIConfigScaling</Template><Values><Standard><GUID>50286</GUID><Name>scaling</Name></Standard>"
        f"<UIConfigScaling><Scalings>{items}</Scalings></UIConfigScaling></Values></Asset>"
    )


def mod(tmp_path, ops: str):
    return fake_mod(tmp_path, "sizes", {"data/base/config/export/assets.xml": f"<ModOps>{ops}</ModOps>"})


def test_the_presets_come_in_the_assets_order_with_the_factors_it_holds():
    found = scalingpresets.read(asset())
    assert [(each.name, each.index, each.factor) for each in found] == [
        (name, index, float(value)) for index, (name, value) in enumerate(SIX)
    ]
    assert not any(each.is_changed for each in found)


def test_an_asset_with_other_names_is_read_as_it_is_and_a_missing_one_gives_none():
    assert [each.name for each in scalingpresets.read(asset((("A", "2"), ("B", "3"))))] == ["A", "B"]
    assert scalingpresets.read(None) == [] and scalingpresets.read(ET.fromstring("<Asset/>")) == []


def test_a_preset_cannot_be_added():
    assert scalingpresets.CAN_ADD is False


def test_a_mods_modop_on_a_factor_is_shown_with_the_mod_that_set_it(tmp_path):
    folder = mod(
        tmp_path,
        '<ModOp Type="merge" GUID="50286" Path="/Values/UIConfigScaling/Scalings/MonitorBig"><Value>1.2</Value></ModOp>',
    )
    found, events = scalingpresets.with_mods(asset(), [folder])
    big = next(each for each in found if each.name == "MonitorBig")
    assert (big.factor, big.base, big.mods, big.is_changed) == (1.2, 1.125, ("sizes",), True)
    assert [each.factor for each in found if each.name != "MonitorBig"] == [0.88, 1.0, 1.25, 1.375, 1.5]
    assert not [event for event in events if event.level == "warning"]


def test_a_folder_without_a_mod_or_a_mod_that_misses_the_asset_changes_nothing(tmp_path):
    other = mod(tmp_path, '<ModOp Type="merge" GUID="1" Path="/Values/Standard"><Name>x</Name></ModOp>')
    found, _events = scalingpresets.with_mods(asset(), [tmp_path / "nowhere", other])
    assert [each.factor for each in found] == [float(value) for _name, value in SIX]
