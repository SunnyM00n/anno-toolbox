"""The kept archive lists are keyed by a format number per kind (docs/build-cache.md, "Format numbers"): a digest of
the code that builds each kind is pinned here, so a change to it fails until the number is raised."""

from __future__ import annotations

import ast
import functools
import hashlib
from pathlib import Path

import pytest

from annotoolbox.othergames import isd1701
from annotoolbox.sources import anno117, overlay

PACKAGE_DIR = Path(overlay.__file__).resolve().parents[1]

# what reads an archive's file table: every list is made from it
ARCHIVE_READING = {
    "formats/rda.py": (
        "INDEX_CACHE_VERSION", "FILE_PATH_BYTES", "FLAG_COMPRESSED", "FLAG_ENCRYPTED", "FLAG_CONTIGUOUS",
        "FLAG_DELETED", "SRdaVersion", "V2_0", "V2_2", "V1_1", "VERSIONS", "V1_HEADER", "V1_ENTRY", "detect_version",
        "_keystream_bytes", "decrypt", "_decode", "SRdaEntry", "CRdaArchive.entries", "CRdaArchive.__iter__",
        "CRdaArchive._load_cached_index", "CRdaArchive._parse_index", "CRdaArchive._walk_blocks",
        "CRdaArchive._parse_v1", "CRdaArchive._parse_block",
    ),
    "formats/inflate.py": ("MAX_INFLATED_BYTES", "inflate"),
}  # fmt: skip
ARCHIVE_MAP_READING = {
    "formats/filedb.py": (
        "SAttrib", "STag", "_pad", "version", "_read_names", "_read_names_v1", "_tables", "_read_tables",
        "_check_size", "read",
    ),
}  # fmt: skip
BUILDERS = {
    "anno117-index": {
        "sources/anno117.py": (
            "SMapEntry", "FLAG_DELETED", "read_archive_map", "_read_entries", "_utf16", "CAnno117Files._archives_in",
            "CAnno117Files.archive_map", "CAnno117Files._build_index", "CAnno117Files._apply_archive_map",
            "CAnno117Files._find_deleted", "CAnno117Files._kept", "CAnno117Files._take_kept",
        ),
        "sources/overlay.py": ("STUDIO_PATH", "normalize"),
        **ARCHIVE_READING,
        **ARCHIVE_MAP_READING,
    },
    "anno117-holders": {
        "sources/anno117.py": ("CAnno117Files._archives_in", "CAnno117Files._all_holders"),
        "sources/overlay.py": ("STUDIO_PATH", "normalize"),
        **ARCHIVE_READING,
    },
    "overlay-index": {
        "sources/overlay.py": (
            "STUDIO_PATH", "normalize", "CSourceTree._read_index", "CSourceTree._list", "CSourceTree._take_list",
        ),
        **ARCHIVE_READING,
    },
    "overlay-index-1701": {
        "sources/overlay.py": ("STUDIO_PATH", "normalize", "CSourceTree._list", "CSourceTree._take_list"),
        "othergames/isd1701.py": ("CTree1701._read_index",),
        **ARCHIVE_READING,
    },
}  # fmt: skip
KINDS = {
    kind.name: kind for kind in (anno117.INDEX_KIND, anno117.HOLDERS_KIND, overlay.LIST_KIND, isd1701.LIST_KIND_1701)
}
# kind -> (format number, digest of its builders). Change a digest only together with its number.
PINNED = {
    # the numbers stand as raised when the archive index cache (formats/rdakept) joined the builders' digest
    "anno117-index": (4, "3942b38780980243"),
    "anno117-holders": (3, "e221f75245d77911"),
    "overlay-index": (3, "abfa24e5f62494e3"),
    "overlay-index-1701": (3, "0a31ee27f3c91808"),
}


def _canonical(node: object) -> str:
    """The code's shape as text, without comments, docstrings, layout or the fields a newer Python adds empty."""
    if isinstance(node, list):
        return "[" + ",".join(_canonical(item) for item in node) + "]"
    if not isinstance(node, ast.AST):
        return repr(node)
    fields = []
    for name, value in ast.iter_fields(node):
        if name == "body" and isinstance(value, list) and value and _is_docstring(value[0]):
            value = value[1:]
        if value is not None and value != []:
            fields.append(f"{name}={_canonical(value)}")
    return f"{type(node).__name__}({','.join(fields)})"


def _is_docstring(node: object) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


@functools.cache
def _definitions(module: str) -> dict[str, ast.AST]:
    """name (``Class.method`` for a method) -> node of everything a module defines at its top or in a class."""
    found: dict[str, ast.AST] = {}

    def take(body: list, prefix: str) -> None:
        for node in body:
            if isinstance(node, ast.FunctionDef | ast.ClassDef):
                found[prefix + node.name] = node
                if isinstance(node, ast.ClassDef):
                    take(node.body, f"{node.name}.")
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        found[prefix + target.id] = node

    take(ast.parse((PACKAGE_DIR / module).read_text(encoding="utf-8")).body, "")
    return found


def builders_digest(name: str) -> str:
    hasher = hashlib.sha256()
    for module, names in sorted(BUILDERS[name].items()):
        for definition in names:
            hasher.update(f"{module}:{definition}={_canonical(_definitions(module)[definition])}\n".encode())
    return hasher.hexdigest()[:16]


@pytest.mark.parametrize("name", sorted(PINNED))
def test_the_code_that_builds_a_kept_list_is_the_one_its_format_number_stands_for(name: str):
    pinned_format, pinned_digest = PINNED[name]
    kind, digest = KINDS[name], builders_digest(name)
    assert (kind.format, digest) == (pinned_format, pinned_digest), (
        f"The code that builds the kept list {name!r} changed, and lists the old code made would still be read. "
        f"Raise the format number of the kind {name!r} (its SKind in the module under sources/), then pin the new "
        f"number and digest in PINNED of {Path(__file__).name}: ({max(kind.format, pinned_format + 1)}, {digest!r})."
    )


def test_every_registered_archive_list_kind_is_pinned():
    assert set(KINDS) == set(PINNED) == set(BUILDERS)


def test_the_digest_ignores_comments_docstrings_and_layout_but_not_the_code():
    def shape(source: str) -> str:
        return _canonical(ast.parse(source).body[0])

    base = shape("def f(a):\n    return a + 1\n")
    assert shape('def f(a):\n    """Say."""\n    # why\n    return (a\n            + 1)\n') == base
    assert shape("def f(a):\n    return a + 2\n") != base
