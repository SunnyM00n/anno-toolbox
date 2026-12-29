"""The WinUI 3 look's value table (``suite/look/winuivalues.py``, written by ``scripts/winui_values.py``): the generator
on stand-in resource files (what it reads, what it refuses) and the reader on the tracked table."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import winui_values
from annotoolbox.suite.look import winuivalues

REPO_ROOT = Path(__file__).resolve().parents[3]

HEAD = (
    '<ResourceDictionary xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" '
    'xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">'
)


def themed(per_theme: dict[str, str], outside: str = "") -> str:
    """A resource file with a theme dictionary per key of ``per_theme`` and ``outside`` beside them."""
    inner = "".join(f'<ResourceDictionary x:Key="{key}">{body}</ResourceDictionary>' for key, body in per_theme.items())
    themes = f"<ResourceDictionary.ThemeDictionaries>{inner}</ResourceDictionary.ThemeDictionaries>"
    return f"{HEAD}{themes}{outside}</ResourceDictionary>"


def sources() -> dict[str, str]:
    """Stand-in source files that hold every value the generator names: the dark theme's colours count up from
    #01..., the light theme's from #A0..., each measure is its place in the list."""

    def colors(first: int) -> str:
        return "".join(
            f'<Color x:Key="{key}">#{first + at:02X}0000</Color>' for at, key in enumerate(winui_values.COLORS)
        )

    def brush(fallback: str) -> str:
        return f'<AcrylicBrush x:Key="{winui_values.ACRYLIC_BRUSH}" FallbackColor="{fallback}" TintOpacity="0.15"/>'

    files = {
        winui_values.COLOR_FILE: themed({"Default": colors(0x01), "Light": colors(0xA0), "HighContrast": colors(0xE0)}),
        winui_values.ACRYLIC_FILE: themed({"Default": brush("#2C2C2C"), "Light": brush("#F9F9F9")}),
        winui_values.COMPACT_FILE: HEAD
        + "".join(f'<x:Double x:Key="{key}">{24 + at}</x:Double>' for at, key in enumerate(winui_values.COMPACT))
        + "</ResourceDictionary>",
    }
    for name, keys in winui_values.MEASURES.items():
        body = "".join(f'<x:Double x:Key="{key}">{at + 1}</x:Double>' for at, key in enumerate(keys))
        files[name] = f"{HEAD}{body}</ResourceDictionary>"
    return files


def test_the_table_holds_each_named_value_of_its_theme():
    made = winui_values.table(sources())
    first = winui_values.COLORS[0]
    assert made["colors"]["dark"][first] == "#010000" and made["colors"]["light"][first] == "#A00000"
    assert set(made["colors"]["dark"]) == {*winui_values.COLORS, winui_values.ACRYLIC_KEY}
    assert made["colors"]["dark"][winui_values.ACRYLIC_KEY] == "#2C2C2C"  # the brush's fallback, an attribute
    assert made["colors"]["light"][winui_values.ACRYLIC_KEY] == "#F9F9F9"
    assert made["compact"] == {key: 24 + at for at, key in enumerate(winui_values.COMPACT)}
    assert made["measures"]["ControlCornerRadius"] == 1 and made["measures"]["OverlayCornerRadius"] == 2
    assert made["source"]["commit"] == winui_values.SOURCE["commit"] and made["source"]["license"] == "MIT"
    assert json.loads(winui_values.render(made)) == made and winui_values.render(made).endswith("\n")


def test_a_measure_outside_the_theme_dictionaries_counts_before_one_inside():
    name = "CommonStyles/Button_themeresources.xaml"
    files = sources()
    files[name] = themed(
        {"HighContrast": '<Thickness x:Key="ButtonPadding">9,9,9,9</Thickness>',
         "Default": '<Thickness x:Key="ButtonPadding">1,2,3,4</Thickness>'},
        '<Thickness x:Key="ButtonPadding">11,5,11,6</Thickness>',
    )  # fmt: skip
    assert winui_values.table(files)["measures"]["ButtonPadding"] == [11, 5, 11, 6]
    files[name] = themed({"HighContrast": '<Thickness x:Key="ButtonPadding">9,9,9,9</Thickness>',
                          "Default": '<Thickness x:Key="ButtonPadding">1,2,3,4</Thickness>'})  # fmt: skip
    assert winui_values.table(files)["measures"]["ButtonPadding"] == [1, 2, 3, 4]  # never the contrast theme's


def test_a_measure_is_a_number_or_the_numbers_of_a_thickness():
    assert winui_values.number("24", "x") == 24 and winui_values.number("1.5", "x") == 1.5
    assert winui_values.number("11,5,11,6", "x") == [11, 5, 11, 6] and winui_values.number("8 4", "x") == [8, 4]
    for text in ("", "Auto", "{StaticResource Other}"):
        with pytest.raises(winui_values.CSourceError):
            winui_values.number(text, "x")


@pytest.mark.parametrize("text", ["", "#12345", "#GG0000", "202020", "{ThemeResource SystemAccentColor}", "Red"])
def test_a_value_that_is_no_colour_is_refused(text):
    with pytest.raises(winui_values.CSourceError):
        winui_values.color(text, "x")
    assert winui_values.color(" #0fffffff ", "x") == "#0FFFFFFF"


@pytest.mark.parametrize("text", [
    '<!DOCTYPE r [<!ENTITY big "aaaaaaaaaa">]><r>&big;</r>',  # an entity that could be made to grow
    '<?xml version="1.0"?><!DOCTYPE r SYSTEM "file:///c:/secret"><r/>',  # a file of this machine
    "<r><!ENTITY x 'y'></r>",
    "<ResourceDictionary><unclosed></ResourceDictionary>",
    "not XML at all",
    "",
])  # fmt: skip
def test_a_source_file_that_is_no_plain_xml_is_refused(text):
    with pytest.raises(winui_values.CSourceError):
        winui_values.resources(text, "bad.xaml")


def test_a_table_with_a_gap_is_never_made():
    files = sources()
    del files[winui_values.COMPACT_FILE]
    with pytest.raises(winui_values.CSourceError, match="missing source file"):
        winui_values.table(files)
    files = sources()
    gone = winui_values.COLORS[3]
    files[winui_values.COLOR_FILE] = files[winui_values.COLOR_FILE].replace(f'x:Key="{gone}"', 'x:Key="Renamed"', 1)
    with pytest.raises(winui_values.CSourceError, match=gone):
        winui_values.table(files)
    files = sources()
    files[winui_values.ACRYLIC_FILE] = files[winui_values.ACRYLIC_FILE].replace("FallbackColor", "Other")
    with pytest.raises(winui_values.CSourceError, match="no colour"):
        winui_values.table(files)
    files = sources()
    files[winui_values.COMPACT_FILE] = files[winui_values.COMPACT_FILE].replace(">24<", ">Auto<")
    with pytest.raises(winui_values.CSourceError, match="no number"):
        winui_values.table(files)


def test_the_notice_names_the_source_and_carries_the_license():
    text = winui_values.notice(
        "MIT License\r\n\r\n   Copyright (c) Microsoft Corporation.\r\n\r\nPermission is ...\r\n"
    )
    assert winui_values.SOURCE["commit"] in text and winui_values.SOURCE["tag"] in text
    assert "MIT License\n\nCopyright (c) Microsoft Corporation.\n\nPermission is ...\n" in text and "\r" not in text


def test_the_tracked_table_is_what_the_generator_writes_and_has_its_notice():
    values = json.loads(winui_values.TABLE.read_text(encoding="utf-8"))
    assert winui_values.TABLE == winuivalues.DATA and winui_values.render(values) == winui_values.TABLE.read_text(
        encoding="utf-8"
    )
    assert values["source"] == {**winui_values.SOURCE, "files": values["source"]["files"]}  # the pin in the script
    assert set(values["colors"]["dark"]) == set(values["colors"]["light"]) == {
        *winui_values.COLORS, winui_values.ACRYLIC_KEY}  # fmt: skip
    assert set(values["measures"]) == {key for keys in winui_values.MEASURES.values() for key in keys}
    assert set(values["compact"]) == set(winui_values.COMPACT)
    notice = winui_values.NOTICE.read_text(encoding="utf-8")
    assert "MIT License" in notice and "Copyright (c) Microsoft Corporation" in notice
    assert winui_values.SOURCE["commit"] in notice


def test_the_reader_refuses_a_file_that_is_no_table(tmp_path):
    for at, text in enumerate(("[]", "{}", '{"source": {}, "colors": {"dark": {}}, "measures": {}, "compact": {}}')):
        path = tmp_path / f"{at}.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="WinUI value table|scheme"):
            winuivalues.load(path)
    with pytest.raises(ValueError, match="Expecting|JSON"):
        (tmp_path / "cut.json").write_text('{"source": ', encoding="utf-8")
        winuivalues.load(tmp_path / "cut.json")
    with pytest.raises(OSError):
        winuivalues.load(tmp_path / "none.json")


def test_a_translucent_colour_is_laid_over_the_surface_it_stands_on():
    assert winuivalues.channels("#0FFFFFFF") == (0x0F, 255, 255, 255) and winuivalues.channels("#202020")[0] == 255
    assert winuivalues.over("#202020", "#ffffff") == "#202020"  # an opaque one stays
    assert winuivalues.over("#00FFFFFF", "#123456") == "#123456"
    assert winuivalues.over("#80FFFFFF", "#000000") == "#808080"
    for bad in ("#12345", "", "#1234567890"):
        with pytest.raises(ValueError, match="no colour"):
            winuivalues.channels(bad)


@pytest.mark.parametrize(("scheme", "bg", "panel", "text"), [
    ("dark", "#202020", "#282828", "#ffffff"),
    ("light", "#f3f3f3", "#f9f9f9", "#1a1a1a"),
])  # fmt: skip
def test_the_colours_are_winuis_under_the_themes_keys(scheme, bg, panel, text):
    colors = winuivalues.colors(scheme)
    assert (colors["bg"], colors["panel"], colors["text"]) == (bg, panel, text)
    assert colors["accent"] == winuivalues.FALLBACK_ACCENT[scheme] == colors["accent_text"]
    assert winuivalues.colors(scheme, "#123456")["accent"] == "#123456"
    opaque = {**colors, **winuivalues.surfaces(scheme)}
    assert all(len(value) == 7 and value == value.lower() for value in opaque.values()), opaque
    assert winuivalues.surfaces(scheme)["flyout"] == {"dark": "#2c2c2c", "light": "#f9f9f9"}[scheme]


def test_the_measures_are_winuis_compact_density_and_type():
    assert winuivalues.compact("TextControlThemeMinHeight") == 24 and winuivalues.compact("ComboBoxMinHeight") == 24
    assert winuivalues.compact("TreeViewItemMinHeight") == 24 and winuivalues.compact("ListViewItemMinHeight") == 32
    assert winuivalues.measure("CheckBoxSize") == 20 and winuivalues.measure("ButtonPadding") == [11, 5, 11, 6]
    assert winuivalues.points("BodyTextBlockFontSize") == 10.5 and winuivalues.points("CaptionTextBlockFontSize") == 9.0
    assert winuivalues.font_family(["Arial", "Segoe UI", "Segoe UI Variable"]) == "Segoe UI Variable"
    assert winuivalues.font_family(["Segoe UI"]) == "Segoe UI" and winuivalues.font_family(["DejaVu Sans"]) == ""
    with pytest.raises(KeyError):
        winuivalues.measure("NoSuchResource")
