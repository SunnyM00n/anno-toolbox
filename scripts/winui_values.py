#!/usr/bin/env python3
"""Write the WinUI 3 look's value table from Microsoft's WinUI sources (docs/ux-design.md, G.1 and G.8).

    python scripts/winui_values.py            # download the pinned files, write the table and the notice
    python scripts/winui_values.py --check    # the same, but only say whether the tracked table is up to date

The sources are the theme resource files of ``microsoft/microsoft-ui-xaml`` (MIT) at ``SOURCE``'s commit. They are
downloaded into a new folder under ``out/`` and deleted afterwards; nothing of them is tracked but the values named
in ``COLORS`` and ``MEASURES`` and the license text beside them. ``table(files)`` is the part without the network.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "annotoolbox" / "suite" / "data"
TABLE = DATA / "winui3-values.json"
NOTICE = DATA / "winui3-values.LICENSE.txt"
SOURCE = {
    "repository": "https://github.com/microsoft/microsoft-ui-xaml",
    "tag": "winui3/release/2.7.2",  # WinUI 3 in Windows App SDK 2.7.2
    "commit": "1b5b1a0ccc05ce5c8b5931dc303666975b57f498",
    "folder": "src/controls/dev",
    "license": "MIT",
    "copyright": "Copyright (c) Microsoft Corporation",
}
RAW = "https://raw.githubusercontent.com/microsoft/microsoft-ui-xaml/{commit}/{path}"
LICENSE_FILE = "LICENSE"  # at the repository's root
XAML = "{http://schemas.microsoft.com/winfx/2006/xaml}"
THEMES = {"dark": "Default", "light": "Light"}  # our scheme: the key of WinUI's theme dictionary
MOST_BYTES = 4 << 20  # no file of the sources comes near it

COLOR_FILE = "CommonStyles/Common_themeresources_any.xaml"
COLORS = (
    "SolidBackgroundFillColorBase",
    "SolidBackgroundFillColorTertiary",
    "SolidBackgroundFillColorQuarternary",
    "LayerFillColorDefault",
    "ControlFillColorDefault",
    "ControlFillColorSecondary",
    "ControlFillColorTertiary",
    "ControlFillColorDisabled",
    "ControlFillColorInputActive",
    "ControlStrongFillColorDefault",
    "SubtleFillColorSecondary",
    "SubtleFillColorTertiary",
    "ControlStrokeColorDefault",
    "ControlStrokeColorSecondary",
    "ControlStrongStrokeColorDefault",
    "CardStrokeColorDefault",
    "CardStrokeColorDefaultSolid",
    "CardBackgroundFillColorDefault",
    "SurfaceStrokeColorDefault",
    "SurfaceStrokeColorFlyout",
    "DividerStrokeColorDefault",
    "TextFillColorPrimary",
    "TextFillColorSecondary",
    "TextFillColorTertiary",
    "TextFillColorDisabled",
    "TextOnAccentFillColorPrimary",
    "FocusStrokeColorOuter",
    "FocusStrokeColorInner",
    "SystemFillColorCritical",
    "SystemFillColorCaution",
    "SystemFillColorSuccess",
    "SystemFillColorCriticalBackground",
    "SystemFillColorCautionBackground",
)
# A flyout's colour where there is no Acrylic: the brush's fallback (an attribute, not a colour resource).
ACRYLIC_FILE = "Materials/Acrylic/AcrylicBrush_themeresources.xaml"
ACRYLIC_BRUSH, ACRYLIC_ATTRIBUTE = "AcrylicBackgroundFillColorDefaultBrush", "FallbackColor"
ACRYLIC_KEY = "AcrylicBackgroundFillColorDefaultFallback"
MEASURES = {
    "CommonStyles/CornerRadius_themeresources.xaml": ("ControlCornerRadius", "OverlayCornerRadius"),
    "CommonStyles/TextBlock_themeresources.xaml": (
        "CaptionTextBlockFontSize",
        "BodyTextBlockFontSize",
        "SubtitleTextBlockFontSize",
    ),
    "CommonStyles/Button_themeresources.xaml": ("ButtonPadding",),
    "CommonStyles/CheckBox_themeresources.xaml": ("CheckBoxSize", "CheckBoxGlyphSize"),
    "CommonStyles/ListViewItem_themeresources.xaml": ("ListViewItemMinHeight",),
    "CommonStyles/ToolTip_themeresources.xaml": (
        "ToolTipContentThemeFontSize",
        "ToolTipBorderPadding",
        "ToolTipMaxWidth",
    ),
    "CommonStyles/ScrollBar_themeresources.xaml": ("ScrollBarSize",),
    "CommonStyles/MenuFlyout_themeresources.xaml": ("MenuFlyoutItemThemePaddingNarrow", "MenuFlyoutItemMargin"),
    "CommonStyles/ContentDialog_themeresources.xaml": ("ContentDialogPadding", "ContentDialogButtonSpacing"),
    "ComboBox/ComboBox_themeresources.xaml": ("ComboBoxMinHeight",),
    "TreeView/TreeView_themeresources.xaml": ("TreeViewItemMinHeight",),
    "MenuBar/MenuBar_themeresources.xaml": ("MenuBarHeight", "MenuBarItemButtonPadding"),
    "TabView/TabView_themeresources.xaml": ("TabViewItemMinHeight", "TabViewItemHeaderFontSize"),
}
COMPACT_FILE = "dll/DensityStyles/Compact.xaml"
COMPACT = ("TextControlThemeMinHeight", "ComboBoxMinHeight", "TreeViewItemMinHeight", "ListViewItemMinHeight")
SCOPES = ("", "Default", "Light")  # where a measure is looked for: outside the theme dictionaries first


class CSourceError(ValueError):
    """A source file is not what the table can be read from: no XML, a document type, a missing key."""


def files_needed() -> tuple[str, ...]:
    """The source files the table is read from, relative to ``SOURCE['folder']``."""
    return (COLOR_FILE, ACRYLIC_FILE, *MEASURES, COMPACT_FILE)


def resources(text: str, name: str = "") -> dict[tuple[str, str], dict]:
    """The keyed resources of one XAML file: ``(scope, key)`` to ``{"text": ..., **attributes}``, ``scope`` being the
    key of the theme dictionary the resource stands in ("" outside one). The first of a scope counts. The text is
    data from the network: one with a document type or an entity declaration is refused, nothing in it is run."""
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise CSourceError(f"{name}: a document type or entity declaration; XAML has none")
    try:
        root = ElementTree.fromstring(text)  # declarations are refused above
    except ElementTree.ParseError as error:
        raise CSourceError(f"{name}: not XML ({error})") from error
    found: dict[tuple[str, str], dict] = {}

    def walk(element, scope: str) -> None:
        key = element.get(XAML + "Key")
        if key is not None and element.tag.rsplit("}", 1)[-1] == "ResourceDictionary":
            scope = key  # a theme dictionary: what it holds belongs to that theme
        elif key is not None:
            found.setdefault((scope, key), {"text": (element.text or "").strip(), **element.attrib})
        for child in element:
            walk(child, scope)

    walk(root, "")
    return found


def number(text: str, where: str) -> float | int | list:
    """A measure as WinUI writes it: one number, or the numbers of a thickness or corner radius ("11,5,11,6")."""
    try:
        parts = [float(part) for part in text.replace(" ", ",").split(",") if part]
    except ValueError as error:
        raise CSourceError(f"{where}: {text!r} is no number") from error
    if not parts:
        raise CSourceError(f"{where}: no value")
    whole = [int(part) if part == int(part) else part for part in parts]
    return whole[0] if len(whole) == 1 else whole


def color(text: str, where: str) -> str:
    """A colour as WinUI writes it, ``#RRGGBB`` or ``#AARRGGBB``, upper case."""
    value = text.strip().upper()
    if len(value) not in (7, 9) or not value.startswith("#") or any(c not in "0123456789ABCDEF" for c in value[1:]):
        raise CSourceError(f"{where}: {text!r} is no colour")
    return value


def _measure(found: dict, key: str, where: str) -> float | int | list:
    for scope in SCOPES:
        if (scope, key) in found:
            return number(found[(scope, key)]["text"], f"{where}: {key}")
    raise CSourceError(f"{where}: no resource {key}")


def table(files: dict[str, str]) -> dict:
    """The value table from the source files' texts (by their path below the source folder). Raises ``CSourceError``
    on a file that is missing or lacks a value: a table with a gap is never written."""
    missing = [name for name in files_needed() if name not in files]
    if missing:
        raise CSourceError("missing source file(s): " + ", ".join(missing))
    themed = resources(files[COLOR_FILE], COLOR_FILE)
    brushes = resources(files[ACRYLIC_FILE], ACRYLIC_FILE)
    colors: dict[str, dict[str, str]] = {}
    for scheme, scope in THEMES.items():
        absent = [key for key in COLORS if (scope, key) not in themed]
        if absent or (scope, ACRYLIC_BRUSH) not in brushes:
            raise CSourceError(f"{scope}: no resource {', '.join(absent) or ACRYLIC_BRUSH}")
        colors[scheme] = {key: color(themed[(scope, key)]["text"], f"{scope}: {key}") for key in COLORS}
        fallback = brushes[(scope, ACRYLIC_BRUSH)].get(ACRYLIC_ATTRIBUTE, "")
        colors[scheme][ACRYLIC_KEY] = color(fallback, f"{scope}: {ACRYLIC_BRUSH}")
    measures = {
        key: _measure(resources(files[name], name), key, name) for name, keys in MEASURES.items() for key in keys
    }
    dense = resources(files[COMPACT_FILE], COMPACT_FILE)
    compact = {key: _measure(dense, key, COMPACT_FILE) for key in COMPACT}
    files_read = {"colors": [COLOR_FILE, ACRYLIC_FILE], "measures": list(MEASURES), "compact": [COMPACT_FILE]}
    return {"source": {**SOURCE, "files": files_read}, "colors": colors, "measures": measures, "compact": compact}


def render(values: dict) -> str:
    """The table as the file's text."""
    return json.dumps(values, indent=1, ensure_ascii=False) + "\n"


def notice(license_text: str) -> str:
    """The notice beside the table: where the values are from, and the license they came under."""
    head = (
        f"The values in {TABLE.name} are taken from the theme resources of WinUI\n"
        f"({SOURCE['repository']}, tag {SOURCE['tag']},\ncommit {SOURCE['commit']}), which is under this license:\n\n"
    )
    body = "\n".join(line.strip() for line in license_text.strip().splitlines())
    return head + body + "\n"


def download(folder: Path) -> tuple[dict[str, str], str]:
    """The source files and the license text, fetched into ``folder`` (new, emptied by the caller afterwards)."""
    texts: dict[str, str] = {}
    for name in (*files_needed(), LICENSE_FILE):
        path = name if name == LICENSE_FILE else f"{SOURCE['folder']}/{name}"
        url = RAW.format(commit=SOURCE["commit"], path=path)
        with urllib.request.urlopen(url, timeout=60) as answer:  # a fixed https address
            data = answer.read(MOST_BYTES + 1)
        if len(data) > MOST_BYTES:
            raise CSourceError(f"{name}: larger than {MOST_BYTES} bytes")
        target = folder / name.replace("/", "_")
        target.write_bytes(data)
        texts[name] = target.read_text(encoding="utf-8-sig")
    return texts, texts.pop(LICENSE_FILE)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing; fail when the tracked files differ")
    arguments = parser.parse_args(argv)
    (ROOT / "out").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="winui-src-", dir=ROOT / "out"))
    try:
        texts, license_text = download(folder)
        wanted = {TABLE: render(table(texts)), NOTICE: notice(license_text)}
    except (CSourceError, OSError) as error:
        print(f"winui_values: {error}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    stale = [path for path, text in wanted.items() if not path.is_file() or path.read_text(encoding="utf-8") != text]
    if arguments.check:
        print("winui_values: up to date" if not stale else "winui_values: differs: " + ", ".join(p.name for p in stale))
        return 1 if stale else 0
    for path, text in wanted.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    counts = json.loads(wanted[TABLE])
    print(
        f"winui_values: {len(counts['colors']['dark'])} colours per scheme, {len(counts['measures'])} measures, "
        f"{len(counts['compact'])} compact measures from {SOURCE['tag']} ({SOURCE['commit'][:8]})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
