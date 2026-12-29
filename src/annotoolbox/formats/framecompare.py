"""Map template files compared node by node: the schema build against 117's own files, or two builds of one mod.

``compare_bytes`` compares one file's two versions by its suffix (``.a7t``, ``.a7tinfo``, ``.a7te``) and gives the
differences with their paths; ``compare_folders`` does it for every template file two mod folders share and lists the
files only one has. A node's name ids and the tables that hold them are not compared: only the tree, the order of
siblings and the attribute bytes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import filedb, rda
from .a7mread import GAMEDATA
from .errors import CFormatError

SUFFIXES = (".a7t", ".a7tinfo", ".a7te")
NESTED = "AreaManagerData/#1/Data"  # the attribute that holds a FileDB document of its own (a path's end)
ONLY_OLD, ONLY_NEW, VALUE, ORDER = "only old", "only new", "value", "order"
PREVIEW_BYTES = 24


class CTemplateCompareError(CFormatError):
    """A template file that holds no document to compare."""


@dataclass(frozen=True)
class SDifference:
    """One place two files differ: its ``path`` (``Name[k]`` the k-th of equal sibling names), what differs and how each
    side reads."""

    path: str
    kind: str
    old: str = ""
    new: str = ""


def read_document(data: bytes, suffix: str) -> filedb.STag:
    """A template file as its document: the ``gamedata.data`` of an ``.a7t``, an ``.a7tinfo`` as it is."""
    try:
        if suffix == ".a7t":
            data = rda.CRdaArchive.from_bytes(data, "template.rda").read(GAMEDATA)
        return filedb.read(data)
    except (rda.CRdaError, filedb.CFileDBError, FileNotFoundError) as error:  # the last: no gamedata.data member
        raise CTemplateCompareError(f"no document in the {suffix} file: {error}") from error


def _preview(data: bytes) -> str:
    more = "..." if len(data) > PREVIEW_BYTES else ""
    return f"{len(data)} bytes {data[:PREVIEW_BYTES].hex(' ')}{more}"


def _labelled(children: list) -> list[tuple[str, filedb.STag | filedb.SAttrib]]:
    """Each child with its label: the name, ``[k]`` after it when a sibling has the same one."""
    totals: dict[str, int] = {}
    for child in children:
        totals[child.name] = totals.get(child.name, 0) + 1
    seen: dict[str, int] = {}
    out = []
    for child in children:
        seen[child.name] = seen.get(child.name, 0) + 1
        out.append((child.name if totals[child.name] == 1 else f"{child.name}[{seen[child.name] - 1}]", child))
    return out


def _compare_attributes(path: str, old: filedb.SAttrib, new: filedb.SAttrib, out: list[SDifference]) -> None:
    if path.endswith(NESTED):
        try:
            _compare_tags(f"{path}#doc", filedb.read(old.data), filedb.read(new.data), out)
            return
        except filedb.CFileDBError:
            pass  # not a document on one side: the bytes below say so
    if old.data != new.data:
        out.append(SDifference(path, VALUE, _preview(old.data), _preview(new.data)))


def _compare_tags(path: str, old: filedb.STag, new: filedb.STag, out: list[SDifference]) -> None:
    old_children, new_children = dict(_labelled(old.children)), dict(_labelled(new.children))
    for label in old_children.keys() - new_children.keys():
        out.append(SDifference(f"{path}/{label}", ONLY_OLD))
    for label in new_children.keys() - old_children.keys():
        out.append(SDifference(f"{path}/{label}", ONLY_NEW))
    if old_children.keys() == new_children.keys() and list(old_children) != list(new_children):
        out.append(SDifference(path, ORDER, " ".join(old_children), " ".join(new_children)))
    for label, old_child in old_children.items():
        new_child = new_children.get(label)
        child_path = f"{path}/{label}"
        if new_child is None:
            continue
        if isinstance(old_child, filedb.STag) and isinstance(new_child, filedb.STag):
            _compare_tags(child_path, old_child, new_child, out)
        elif isinstance(old_child, filedb.SAttrib) and isinstance(new_child, filedb.SAttrib):
            _compare_attributes(child_path, old_child, new_child, out)
        else:  # a tag on one side and an attribute on the other
            out.append(SDifference(child_path, VALUE, type(old_child).__name__, type(new_child).__name__))


def compare_documents(old: filedb.STag, new: filedb.STag) -> list[SDifference]:
    """The differences between two documents' trees (none: they hold the same nodes, order and bytes)."""
    out: list[SDifference] = []
    _compare_tags("", old, new, out)
    return out


def compare_bytes(old: bytes, new: bytes, suffix: str) -> list[SDifference]:
    """The differences between two versions of one template file; an ``.a7te`` is compared as text."""
    if suffix == ".a7te":
        return [] if old == new else [SDifference("", VALUE, _preview(old), _preview(new))]
    return compare_documents(read_document(old, suffix), read_document(new, suffix))


def template_files(folder: Path) -> dict[str, Path]:
    """Every template file under ``folder`` by its path relative to it (with ``/``)."""
    return {
        path.relative_to(folder).as_posix(): path
        for path in sorted(folder.rglob("*"))
        if path.is_file() and path.suffix in SUFFIXES
    }


def compare_folders(old: Path, new: Path) -> dict:
    """Every template file the two mod folders share compared (``compare_bytes``), and the ones only one has: the
    report's ``files`` hold each shared file's differences as ``{path, kind, old, new}`` rows."""
    old_files, new_files = template_files(old), template_files(new)
    files = {}
    for name in sorted(old_files.keys() & new_files.keys()):
        differences = compare_bytes(old_files[name].read_bytes(), new_files[name].read_bytes(), Path(name).suffix)
        files[name] = [vars(difference) for difference in differences]
    return {
        "shared": len(files),
        "identical": sum(1 for rows in files.values() if not rows),
        "only old": sorted(old_files.keys() - new_files.keys()),
        "only new": sorted(new_files.keys() - old_files.keys()),
        "files": files,
    }
