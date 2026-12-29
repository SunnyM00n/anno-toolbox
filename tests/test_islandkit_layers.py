"""The island core (``islandkit/``) is a layer under the island editor: no Qt outside ``widgets/``, and no module of the
editor application (``editor/``) or of another app. Written imports only; the import by name (``VIEWER_CLASSES``) is
held by ``editor_edition``."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "annotoolbox"
KIT = PACKAGE / "islandkit"
APPS = ("editor", "uiedit", "assetedit", "viewer", "objbuild", "soundedit", "mapedit", "saveedit", "modmgr", "moddiff")


def _imports(path: Path) -> list[tuple[int, str]]:
    """Every import in the file as ``(line, module)``, relative ones resolved to the package's own names."""
    parts = list(path.relative_to(PACKAGE).with_suffix("").parts)
    package = parts[:-1]
    out: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - (node.level - 1)]
                module = ".".join(["annotoolbox", *base, *([node.module] if node.module else [])])
            else:
                module = node.module or ""
            out.append((node.lineno, module))
            out += [(node.lineno, f"{module}.{alias.name}") for alias in node.names]
    return out


def test_no_module_of_the_island_core_imports_qt_outside_its_widgets():
    found = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line}: {module}"
        for path in sorted(KIT.rglob("*.py"))
        if "widgets" not in path.relative_to(KIT).parts
        for line, module in _imports(path)
        if module.split(".")[0] in ("PySide6", "shiboken6")
    ]
    assert not found, "Qt belongs in islandkit/widgets/:\n" + "\n".join(found)


def test_the_island_core_imports_no_app():
    found = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line}: {module}"
        for path in sorted(KIT.rglob("*.py"))
        for line, module in _imports(path)
        if module.split(".")[:2] in (["annotoolbox", app] for app in APPS)
    ]
    assert not found, "the island core never imports an app:\n" + "\n".join(found)


def test_the_widgets_are_the_only_place_of_the_core_that_holds_qt():
    widgets = sorted((KIT / "widgets").glob("*.py"))
    assert {path.stem for path in widgets} >= {"__init__", "islandview", "islandrhiview"}
    assert any(module.startswith("PySide6") for path in widgets for _, module in _imports(path))
