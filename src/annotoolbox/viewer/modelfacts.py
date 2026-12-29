"""What a model file says about itself that the game acts on without a word: the conventions of 117's own files an
``.rdm`` breaks, and the vertex elements a material's layout reads that its mesh lacks (the game draws nothing then).

``convention_problems(data)`` is the list for one ``.rdm``; ``lacking_elements(config_text, read)`` the list for one
model config, with ``read(name)`` giving a mesh file's bytes (None where it isn't there). No Qt, no game files.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from ..formats.rdmread import CRdmReadError, read_rdm
from ..rdm import conventions

MODEL_BLOCK = "<Config><ConfigType>MODEL</ConfigType>"
_FILE_NAME = re.compile(r"<FileName>([^<]+\.rdm)</FileName>", re.I)
_LAYOUT = re.compile(r"<VertexFormat>([^<]+)</VertexFormat>")


@dataclass(frozen=True)
class SLack:
    """A mesh file that lacks ``lacking`` (element codes such as ``C4b``) of its material's vertex ``layout``."""

    rdm: str
    layout: str
    lacking: tuple[str, ...]


def convention_problems(data: bytes) -> list[str]:
    """How an ``.rdm`` deviates from the conventions of 117's own files (empty when it follows them)."""
    try:
        kind = conventions.classify(read_rdm(data))
    except CRdmReadError as error:
        return [f"unreadable: {error}"]
    return conventions.deviations(data, kind)


def lacking_elements(config_text: str, read: Callable[[str], bytes | None]) -> list[SLack]:
    """Per model of a config, each vertex layout of its materials that the mesh does not hold in full. A mesh that
    is missing or unreadable is not reported here (its own file check says so)."""
    out: list[SLack] = []
    for model in config_text.split(MODEL_BLOCK)[1:]:
        head, _separator, rest = model.partition("<FileName>")
        found = _FILE_NAME.search("<FileName>" + rest)
        if found is None or (data := read(found.group(1))) is None:
            continue
        try:
            codes = {element.code for mesh in read_rdm(data).meshes for element in mesh.elements}
        except CRdmReadError:
            continue
        for layout in sorted(set(_LAYOUT.findall(head))):
            lacking = tuple(token for token in layout.split("_") if token not in codes)
            if lacking:
                out.append(SLack(found.group(1), layout, lacking))
    return out
